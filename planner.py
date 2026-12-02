"""Ad script -> validated scene plan (video_plan.json) for the PehlaDynamic Remotion composition.

The plan is written by an LLM (Groq first, local llama.cpp as fallback; see llm.py) using the
versioned prompt prompts/scene_plan/vN.txt, then checked by validate(). Problems the code can
fix safely (brand spelling, ALL CAPS, missing ids/badges, CTA keyword) are fixed and reported as
warnings; the rest are sent back to the model to repair, a few rounds per backend.

TEMPLATES below is the single source of truth for scene templates: it generates the template
section of the prompt and drives the validator. Keep it in sync with video/src/dynamic/types.ts.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import llm
import scriptgen
from voice import devanagari_for_roman_hindi, roman_hindi_words

ROOT = Path(__file__).resolve().parent
PROMPTS_DIR = ROOT / "prompts"
PLAN_FILE = "video_plan.json"
META_FILE = "video_plan.meta.json"
SPLIT = "=== USER ==="

log = logging.getLogger("pipeline")

BRAND_TTS = "पहला क्लिक"
BRAND_SCREEN = "PehlaClick"
SLOGAN_TTS = "Business का ढिंढोरा, online!"
MAX_STRAY_ROMAN = 3   # at most this many known Hindi words in English letters are fixed in code per voice line
DEVANAGARI_RE = re.compile(r"[ऀ-ॿ]")
DIGIT_RE = re.compile(r"[0-9]")
BRAND_TTS_RE = re.compile(r"pehla\s*-?\s*click", re.IGNORECASE)
BRAND_SCREEN_RE = re.compile(r"\bPehla\s+Click\b")
CAPS_RE = re.compile(r"\b[A-Z]{3,}\b")
LATIN_WORD_RE = re.compile(r"^[A-Za-z]")
LENGTH_TOLERANCE = 1.25   # text up to 25 % over a limit is allowed (templates shrink the font); beyond that it's an error
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def number_words(n: int) -> str:
    """English words for 0..999999 (Hinglish voice lines say numbers in English or Hindi)."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + number_words(n % 100))
    if n < 100000:
        return number_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + number_words(n % 1000))
    return number_words(n // 100000) + " lakh" + ("" if n % 100000 == 0 else " " + number_words(n % 100000))


def spell_digits(text: str) -> str:
    """Replace digits in a voice line with words: 24/7 -> चौबीसों घंटे, ₹250 -> two hundred fifty रुपये, 30% -> thirty percent."""
    text = re.sub(r"\b24\s*[/x×]\s*7\b", "चौबीसों घंटे", text)
    text = re.sub(r"₹\s*([\d,]+)", lambda m: f"{m.group(1)} रुपये", text)
    text = re.sub(r"(\d)\s*%", r"\1 percent", text)

    def word(m: re.Match) -> str:
        digits = m.group(0).replace(",", "")
        return number_words(int(digits)) if len(digits) <= 6 else " ".join(ONES[int(d)] for d in digits)
    return re.sub(r"\d[\d,]*", word, text)


CAPS_ALLOW = {"AI", "UPI", "CRM", "API", "SAAS", "SEO", "GST", "OTP", "SMS", "PDF", "QR", "EMI", "KYC", "IOS", "APP", "DM", "OK", "CEO", "HR", "IT", "ERP", "POS", "24X7",
              "GPS", "RTO", "EV", "CCTV", "ATM", "PAN", "OCR", "IOT", "SOS", "PIN", "TV", "B2B", "B2C", "MRP", "SKU"}

# --------------------------------------------------------------------------- template spec
def S(max_len: int, required: bool = True, hint: str = "") -> dict:
    return {"t": "str", "max": max_len, "req": required, "hint": hint}


EMOJI = {"t": "emoji", "req": True}
EMOJI_OPT = {"t": "emoji", "req": False}


def L(lo: int, hi: int, item: dict, required: bool = True) -> dict:
    return {"t": "list", "min": lo, "max": hi, "item": item, "req": required}


def O(required: bool = True, **fields: dict) -> dict:
    return {"t": "obj", "fields": fields, "req": required}


NUM = {"t": "num", "req": True}
CHOICE_FROM = {"t": "choice", "options": ["them", "me"], "req": True}

TEMPLATES: dict[str, dict] = {
    "hook": {
        "use": "first scene: a plain question or situation the viewer recognises instantly",
        "badge": "PehlaClick",
        "fields": {"emoji": EMOJI, "line1": S(40), "line2": S(34, hint="short punch")},
    },
    "pain_list": {
        "use": "a problem shown as a list (e.g. missed calls 14, unread 37)",
        "badge": "Problem",
        "fields": {"kicker": S(22, False), "headline": S(42), "title": S(26, False, "list title"),
                   "rows": L(3, 5, O(label=S(24), value=S(14, False))), "emoji": EMOJI_OPT, "footer": S(42, False)},
    },
    "chat": {
        "use": "a problem or result shown as a short chat",
        "badge": "Problem",
        "fields": {"kicker": S(22, False), "headline": S(42),
                   "messages": L(2, 4, O(**{"from": CHOICE_FROM}, name=S(16, False), text=S(60), time=S(10, False)))},
    },
    "stat": {
        "use": "one big number; only a number from the script, or sample data with caption 'Sample data'",
        "badge": "Problem",
        "fields": {"kicker": S(22, False), "headline": S(42), "value": NUM, "prefix": S(3, False, "e.g. ₹"),
                   "suffix": S(8, False, "e.g. % or ' hrs'"), "label": S(40), "caption": S(50, False)},
    },
    "before_after": {
        "use": "life before vs. after the solution",
        "badge": "Solution",
        "fields": {"headline": S(36), "beforeLabel": S(24, False), "afterLabel": S(28, False),
                   "before": L(2, 3, S(28)), "after": L(2, 3, S(28))},
    },
    "solution": {
        "use": "introduce PehlaClick (logo is shown automatically) and what it builds for this topic",
        "badge": "Solution",
        "fields": {"headline": S(40), "pillars": L(2, 3, O(emoji=EMOJI, title=S(20), sub=S(28, False)))},
    },
    "phone_screen": {
        "use": "a feature shown as a phone app screen with sample items",
        "badge": "Feature",
        "fields": {"kicker": S(22, False), "headline": S(36), "appTitle": S(20), "appSub": S(28, False),
                   "rows": L(2, 4, O(emoji=EMOJI, title=S(18), sub=S(18, False), badge=S(8, False))),
                   "chips": L(0, 3, O(emoji=EMOJI, text=S(10)), False),
                   "toast": O(False, title=S(20), sub=S(24, False))},
    },
    "feature_grid": {
        "use": "2-4 features or benefits as cards",
        "badge": "Features",
        "fields": {"kicker": S(22, False), "headline": S(40),
                   "cards": L(2, 4, O(emoji=EMOJI, title=S(18), sub=S(28, False)))},
    },
    "steps": {
        "use": "how it works / how PehlaClick works with you, 3-5 steps",
        "badge": "Process",
        "fields": {"kicker": S(22, False), "headline": S(40),
                   "steps": L(3, 5, O(emoji=EMOJI, title=S(18))), "footer": S(44, False)},
    },
    "cta": {
        "use": "last scene: closing line (handle and DM keyword are added automatically)",
        "badge": "PehlaClick",
        "fields": {"line": S(40)},
    },
}
AUTO_CTA_FIELDS = ("keyword", "handle", "services", "slogan")


def _field_doc(spec: dict) -> str:
    t = spec["t"]
    opt = "" if spec.get("req", True) else "?"
    if t == "str":
        return f"text≤{spec['max']}{opt}" + (f" ({spec['hint']})" if spec.get("hint") else "")
    if t == "emoji":
        return f"emoji{opt}"
    if t == "num":
        return "number"
    if t == "choice":
        return "|".join(f'"{o}"' for o in spec["options"])
    if t == "list":
        return f"[{spec['min']}-{spec['max']} × {_field_doc(spec['item'])}]{opt}"
    if t == "obj":
        inner = ", ".join(f"{k}: {_field_doc(v)}" for k, v in spec["fields"].items())
        return "{" + inner + "}" + opt
    return t


def templates_doc() -> str:
    lines = []
    for name, tpl in TEMPLATES.items():
        fields = ", ".join(f"{k}: {_field_doc(v)}" for k, v in tpl["fields"].items())
        lines.append(f"- {name}: {tpl['use']}.\n  props {{{fields}}}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- helpers
def plain(s: str) -> str:
    return s.replace("*", "")


def word_count(s: str) -> int:
    return len(re.findall(r"\S+", s))


def estimate_seconds(tts: str) -> float:
    """Fallback scene length when there is no voice clip (~2.4 words per second + a pause)."""
    return round(min(11.0, max(4.0, word_count(tts) / 2.4 + 1.2)), 1)


def source_terms(source_text: str) -> dict:
    """Names and numbers in the source reel (a remake of someone else's reel must not reuse them)."""
    numbers = sorted({n.replace(",", "") for n in re.findall(r"\d[\d,]{2,}", source_text)})
    names = sorted({w for w in re.findall(r"\b[A-Z][a-z]{3,}\b", source_text)})
    return {"numbers": numbers, "names": names}


# --------------------------------------------------------------------------- topic check
# Function words and words every PehlaClick ad uses; they don't show what a scene is about.
STOPWORDS = set("""
the and for with your you our are was this that from into have has not but all can will just more very also
then than when what who how why where which them they their there here its it's one two ek aur hai hain ho hota
hoti hote ka ki ke ko se me mein par pe tak bhi hi na nahi kya kaise kab kyun kaun koi kuch sab apna apne aapka
aapke aapki aap hum hamara hamari yeh ye woh wo jo jab tab ab abhi toh to lekin agar bas sirf wala wali wale
kare karo karein kijiye karta karti karte kiya kar raha rahi rahe hua hui hue jata jati jate gaya gayi gaye
pehlaclick pehla click dhindora business online follow app digital software system scene sample data step
है हैं हो होता होती होते का की के को से में पर पे तक भी ही न नहीं क्या कैसे कब क्यों कौन कोई कुछ सब अपना अपने
आपका आपके आपकी आप हम हमारा हमारी यह ये वह वो जो जब तब अब अभी तो लेकिन अगर बस सिर्फ़ सिर्फ वाला वाली वाले
करे करो करें कीजिए करता करती करते किया कर रहा रही रहे हुआ हुई हुए जाता जाती जाते गया गई गए और एक पहला क्लिक
""".split())
WORD_RE = re.compile(r"[ऀ-ॿ]+|[A-Za-z]+")


PHONETIC = [("ph", "f"), ("sh", "s"), ("ch", "c"), ("ck", "k"), ("q", "k"), ("x", "ks"), ("w", "v"), ("z", "j"),
            ("ce", "se"), ("ci", "si"), ("c", "k"), ("th", "t"), ("dh", "d"), ("bh", "b"), ("gh", "g"), ("kh", "k"),
            ("jh", "j"), ("d", "t"), ("y", "")]


def phonetic(word: str) -> str:
    """Consonant key that matches across scripts: "reception" and "रिसेप्शन" -> "rspsn", "phone" and "फोन" -> "fn"."""
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
    s = transliterate(word, sanscript.DEVANAGARI, sanscript.ITRANS) if DEVANAGARI_RE.search(word) else word
    s = re.sub(r"[^a-z]", "", s.lower())
    for a, b in PHONETIC:
        s = s.replace(a, b)
    s = re.sub(r"[aeiou]", "", s)
    return re.sub(r"(.)\1+", r"\1", s)


_CONS = re.compile(r"[क-हक़-य़]")
_SIGNS = re.compile(r"[ऺ-ॏॕ-ॗॢॣ]")   # vowel signs, virama, nukta
_VIRAMA, _NUKTA = "्", "़"
_HINGLISH = [("~N", "n"), (".N", "n"), (".h", ""), ("A", "aa"), ("I", "ee"), ("U", "oo"), ("RRi", "ri"),
             ("M", "n"), ("Sh", "sh"), ("Dh", "dh"), ("Th", "th"), ("T", "t"), ("D", "d"), ("N", "n"),
             ("z", "z"), ("w", "v"), ("x", "ksh")]


def _drop_schwa(word: str) -> str:
    """Add a virama where Hindi speech drops the inherent 'a': word-final, and between two
    vowel-bearing syllables (पहला -> पह्ला, क्लिक -> क्लिक्)."""
    chars = list(word)
    units = []   # (index of consonant end, has inherent a)
    i = 0
    while i < len(chars):
        if _CONS.match(chars[i]):
            j = i + 1
            if j < len(chars) and chars[j] == _NUKTA:
                j += 1
            inherent = not (j < len(chars) and _SIGNS.match(chars[j]))
            virama = j < len(chars) and chars[j] == _VIRAMA
            units.append((j - 1, inherent, virama))
            while j < len(chars) and _SIGNS.match(chars[j]):
                j += 1
            i = j
        else:
            units.append((i, False, False))   # independent vowel or other sign
            i += 1
    insert = []
    for k, (end, inherent, _) in enumerate(units):
        if not inherent:
            continue
        last = k == len(units) - 1
        if last and k > 0:
            insert.append(end)
        elif not last and k > 0 and not units[k - 1][2] and not units[k + 1][1]:
            insert.append(end)
    for end in reversed(insert):
        chars.insert(end + 1, _VIRAMA)
    return "".join(chars)


def roman_hinglish(text: str) -> str:
    """Readable Roman Hinglish for Devanagari words; other words are left as they are."""
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
    out = []
    for tok in text.split():
        if not DEVANAGARI_RE.search(tok):
            out.append(tok)
            continue
        s = transliterate(_drop_schwa(tok), sanscript.DEVANAGARI, sanscript.ITRANS)
        for a, b in _HINGLISH:
            s = s.replace(a, b)
        s = s.lower()
        s = re.sub(r"aa\b", "a", s)
        out.append(s)
    return " ".join(out)


def _keys(word: str) -> set[str]:
    w = word.lower()
    key = phonetic(w)
    return {w, "#" + key} if len(key) >= 2 else {w}


def _match(keys: set[str], ref: set[str]) -> bool:
    """Exact word or phonetic-key match; for keys of 5+ consonants also a close fuzzy match ("rsptn" ~ "rspsn")."""
    if keys & ref:
        return True
    for k in keys:
        if k.startswith("#") and len(k) >= 6:
            for r in ref:
                if r.startswith("#") and r[1] == k[1] and abs(len(r) - len(k)) <= 1 and len(r) >= 6 \
                        and difflib.SequenceMatcher(None, k, r).ratio() >= 0.8:
                    return True
    return False


def content_words(text: str) -> list[str]:
    return [w for w in WORD_RE.findall(plain(text).lower()) if len(w) >= 3 and w not in STOPWORDS]


def reference_keys(*texts: str) -> set[str]:
    keys: set[str] = set()
    for t in texts:
        for w in content_words(t):
            keys |= _keys(w)
    return keys


# Offers an ad must not invent (allowed only when the script or source mentions them).
OFFER_WORDS = ("demo", "free", "trial", "discount", "offer", "guarantee", "cashback", "coupon")

# PehlaClick's own words (services, process) are on topic in every video.
BRAND_REFERENCE = ("idea samjhein design build launch process step mobile app android ios website web saas dashboard "
                   "admin panel login payments subscription automation workflow bot chatbot whatsapp team quote "
                   "clear pakka kaam seedhi baat startup entrepreneur solution product digital")


def topic_hint(script: str) -> str:
    """The script's own one-line topic (ad_script v5+ starts with **Topic:** ...), else its first line."""
    m = re.search(r"^\W*Topic\W*:\W*(\w.*)$", script, re.MULTILINE | re.IGNORECASE)
    line = m.group(1) if m else next((l for l in script.splitlines() if l.strip() and not l.lstrip().startswith("#")), "")
    return plain(line).strip(" #*")[:160]


def off_topic_scenes(scenes: list[dict], ref: set[str]) -> list[int]:
    """Indexes of scenes (not the CTA) whose voice line or screen text shares no content word with the
    script or source. Both are checked on their own: a scene that only half matches is still off topic."""
    def hits(words: list[str]) -> bool:
        return any(_match(_keys(w), ref) for w in words)

    bad = []
    for i, s in enumerate(scenes):
        if s.get("template") == "cta":
            continue
        spoken = content_words(s.get("tts", ""))
        screen = [w for _, t in _iter_text(s.get("props", {}), "") for w in content_words(t)]
        if (len(spoken) >= 2 and not hits(spoken)) or (len(screen) >= 3 and not hits(screen)):
            bad.append(i)
    return bad


def _iter_text(obj, path: str):
    """Yield (path, text) for every string in a props tree."""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _iter_text(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _iter_text(v, f"{path}[{i}]")


def _fix_caps(text: str, allow: set[str]) -> str:
    def sub(m: re.Match) -> str:
        w = m.group(0)
        return w if w.upper() in allow else w.capitalize()
    return CAPS_RE.sub(sub, text)


# --------------------------------------------------------------------------- validation
class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.fixes: list[str] = []

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict:
        return {"errors": self.errors, "warnings": self.warnings, "fixes": self.fixes}


def trim_words(text: str, limit: int) -> str:
    """Cut text to at most `limit` visible characters at a word boundary (drops * marks if they'd break)."""
    words, out = text.split(), []
    for w in words:
        if len(plain(" ".join(out + [w]))) > limit:
            break
        out.append(w)
    cut = " ".join(out) or plain(text)[:limit]
    return cut if cut.count("*") % 2 == 0 else plain(cut)


def _stray_roman_words(tts: str, roman: list[str]) -> bool:
    """True when a Devanagari voice line has only a few Hindi words left in English letters
    ("... सिर्फ WhatsApp aur register पे है?"). Those are safe to convert word by word. A line written
    mostly in Roman ("din raat do shifts. Kya aapka pura hisaab ...") also has Hindi words the word list
    doesn't know ("pura"), so it goes to the model to convert the whole line instead."""
    devanagari_words = sum(1 for w in tts.split() if DEVANAGARI_RE.search(w))
    return len(roman) <= MAX_STRAY_ROMAN and devanagari_words >= 3 * len(roman)


def _check_value(value, spec: dict, path: str, rep: Report, allow_caps: set[str], lenient: bool = False):
    """Validate one prop value against its spec. Returns the (possibly fixed) value."""
    t = spec["t"]
    if value is None or value == "" or value == []:
        if spec.get("req", True) and not (t == "list" and spec["min"] == 0):
            rep.errors.append(f"{path}: missing")
        return value
    if t == "str":
        if isinstance(value, (int, float)):
            value = str(value)
        if not isinstance(value, str):
            rep.errors.append(f"{path}: must be text")
            return value
        value = " ".join(value.split())
        if value.count("*") % 2:
            value = plain(value)
            rep.fixes.append(f"{path}: removed unbalanced * marks")
        fixed = _fix_caps(value, allow_caps)
        if fixed != value:
            rep.fixes.append(f"{path}: ALL CAPS word changed to sentence case")
            value = fixed
        if BRAND_SCREEN_RE.search(value):
            value = BRAND_SCREEN_RE.sub(BRAND_SCREEN, value)
            rep.fixes.append(f"{path}: brand written as {BRAND_SCREEN}")
        if DEVANAGARI_RE.search(value) and lenient:
            # Last resort: trim first (often drops the Devanagari tail), then transliterate what is left.
            if len(plain(value)) > spec["max"] * LENGTH_TOLERANCE:
                value = trim_words(value, spec["max"])
            if DEVANAGARI_RE.search(value):
                value = roman_hinglish(value)
            rep.fixes.append(f"{path}: Devanagari changed to Roman Hinglish (last resort)")
            rep.warnings.append(f"{path}: on-screen text was auto-romanized, check it: \"{value}\"")
        elif DEVANAGARI_RE.search(value):
            rep.errors.append(f"{path}: on-screen text must use English letters (write the same Hindi words in Roman "
                              f"Hinglish), not Devanagari: \"{value}\"")
            return value
        n = len(plain(value))
        if n > spec["max"] * LENGTH_TOLERANCE and lenient:
            value = trim_words(value, spec["max"])
            rep.fixes.append(f"{path}: trimmed to {len(plain(value))} characters (last resort)")
            rep.warnings.append(f"{path}: text was cut to fit: \"{value}\"")
        elif n > spec["max"] * LENGTH_TOLERANCE:
            rep.errors.append(f"{path}: {n} characters, max {spec['max']} (shorten: \"{plain(value)}\")")
        elif n > spec["max"]:
            rep.warnings.append(f"{path}: {n} characters, a little over {spec['max']} (font shrinks to fit)")
        return value
    if t == "emoji":
        if not isinstance(value, str) or not value.strip() or re.search(r"[A-Za-z0-9]", value) or len(value) > 8:
            rep.errors.append(f"{path}: must be one emoji")
        return value.strip() if isinstance(value, str) else value
    if t == "num":
        if isinstance(value, str):
            try:
                value = float(value.replace(",", ""))
                rep.fixes.append(f"{path}: text turned into a number")
            except ValueError:
                rep.errors.append(f"{path}: must be a number")
                return value
        if not isinstance(value, (int, float)):
            rep.errors.append(f"{path}: must be a number")
            return value
        return int(value) if float(value).is_integer() else value
    if t == "choice":
        if value not in spec["options"]:
            rep.errors.append(f"{path}: must be one of {spec['options']}")
        return value
    if t == "list":
        if not isinstance(value, list):
            rep.errors.append(f"{path}: must be a list")
            return value
        if not spec["min"] <= len(value) <= spec["max"]:
            rep.errors.append(f"{path}: needs {spec['min']}-{spec['max']} items, got {len(value)}")
        return [_check_value(v, spec["item"], f"{path}[{i}]", rep, allow_caps, lenient) for i, v in enumerate(value)]
    if t == "obj":
        if not isinstance(value, dict):
            rep.errors.append(f"{path}: must be an object")
            return value
        out = {}
        for k, sub in spec["fields"].items():
            v = _check_value(value.get(k), sub, f"{path}.{k}", rep, allow_caps, lenient)
            if v not in (None, "", []):
                out[k] = v
        return out
    return value


def validate(plan: dict, cfg: dict, source_text: str = "", lenient: bool = False, script: str = "") -> tuple[dict, Report]:
    """Check and auto-fix a plan. Returns (fixed plan, report). Errors must be repaired by the model.
    lenient=True (last resort) also trims over-long text at a word boundary instead of rejecting it."""
    rep = Report()
    video = cfg.get("video", {})
    pcfg = cfg.get("planner", {})
    keyword = str(video.get("cta_keyword", "DHINDORA"))
    allow_caps = CAPS_ALLOW | {keyword.upper()}
    banned = [b.lower() for b in video.get("banned_terms", [])]
    lo, hi = int(pcfg.get("min_scenes", 7)), int(pcfg.get("max_scenes", 12))

    if not isinstance(plan, dict) or not isinstance(plan.get("scenes"), list):
        rep.errors.append('top level must be {"title", "caption", "hashtags", "scenes": [...]}')
        return plan, rep
    scenes = plan["scenes"]
    if not lo <= len(scenes) <= hi:
        rep.errors.append(f"scenes: needs {lo}-{hi} scenes, got {len(scenes)}")
    if scenes and scenes[0].get("template") != "hook":
        rep.errors.append("scenes[0]: the first scene must use template \"hook\"")
    if scenes and scenes[-1].get("template") != "cta":
        rep.errors.append("scenes[last]: the last scene must use template \"cta\"")

    seen: set[str] = set()
    total_words = 0
    out_scenes = []
    for i, s in enumerate(scenes):
        path = f"scenes[{i}]"
        if not isinstance(s, dict):
            rep.errors.append(f"{path}: must be an object")
            continue
        tpl = s.get("template")
        if tpl not in TEMPLATES:
            rep.errors.append(f"{path}.template: unknown \"{tpl}\" (use one of: {', '.join(TEMPLATES)})")
            out_scenes.append(s)
            continue
        spec = TEMPLATES[tpl]

        sid = re.sub(r"[^a-z0-9_]+", "_", str(s.get("id") or tpl).lower()).strip("_") or tpl
        if sid in seen:
            sid = f"{sid}_{i + 1}"
        if sid != s.get("id"):
            rep.fixes.append(f"{path}.id set to \"{sid}\"")
        seen.add(sid)

        badge = " ".join(str(s.get("badge") or spec["badge"]).split())[:16]
        badge = BRAND_SCREEN_RE.sub(BRAND_SCREEN, _fix_caps(badge, allow_caps))
        if tpl in ("hook", "cta"):
            badge = BRAND_SCREEN   # opening and closing scenes always carry the brand

        # voice line
        tts = " ".join(str(s.get("tts") or "").split())
        if not tts:
            rep.errors.append(f"{path}.tts: missing voice line")
        else:
            if BRAND_TTS_RE.search(tts):
                tts = BRAND_TTS_RE.sub(BRAND_TTS, tts)
                rep.fixes.append(f"{path}.tts: brand written as {BRAND_TTS}")
            if DIGIT_RE.search(tts):
                tts = spell_digits(tts)
                rep.fixes.append(f"{path}.tts: digits written as words")
            if DEVANAGARI_RE.search(tts):
                converted, changed = devanagari_for_roman_hindi(tts)
                stray = bool(changed) and _stray_roman_words(tts, changed)
                if changed and (stray or lenient):
                    tts = converted
                    rep.fixes.append(f"{path}.tts: Hindi in English letters written in Devanagari ({', '.join(changed)})")
                    if not stray:   # last resort on a mostly-Roman line: other Hindi words may still be Roman
                        rep.warnings.append(f"{path}.tts: Hindi in English letters was auto-converted, check it: \"{tts}\"")
            if not DEVANAGARI_RE.search(tts):
                rep.errors.append(f"{path}.tts: write Hindi words in Devanagari (\"{tts}\")")
            elif roman := roman_hindi_words(tts):
                msg = (f"{path}.tts: write Hindi words in Devanagari, not English letters "
                       f"({', '.join(roman)}); the voice reads them with English sounds: \"{tts}\"")
                (rep.warnings if lenient else rep.errors).append(msg)
            first = tts.split()[0]
            if LATIN_WORD_RE.match(first) and first.upper() != keyword.upper():
                rep.warnings.append(f"{path}.tts starts with an English word (\"{first}\"); the voice model may garble it")
            total_words += word_count(tts)

        props = s.get("props") if isinstance(s.get("props"), dict) else {}
        if not isinstance(s.get("props"), dict):
            rep.errors.append(f"{path}.props: must be an object")
        fixed_props = _check_value(props, {"t": "obj", "fields": spec["fields"], "req": True}, f"{path}.props", rep, allow_caps, lenient)
        if tpl == "stat" and isinstance(fixed_props.get("value"), (int, float)):
            known = re.sub(r"[,\s]", "", f"{script} {source_text}")
            sample = "sample" in str(fixed_props.get("caption", "")).lower()
            if sample and str(fixed_props["value"]) in known and video.get("reuse_source_facts", True):
                fixed_props.pop("caption")   # a real number from the user's own reel is not sample data
                rep.fixes.append(f"{path}.props.caption: removed \"Sample data\" (the number is from the script)")
            elif not sample and str(fixed_props["value"]) not in known:
                if lenient:
                    fixed_props["caption"] = "Sample data"
                    rep.warnings.append(f"{path}.props: number {fixed_props['value']} is not in the script; labelled \"Sample data\"")
                else:
                    rep.errors.append(f"{path}.props.value: {fixed_props['value']} is not in the script, so it is an invented "
                                      f"claim. Use a number from the script, or a sample-data scene with caption \"Sample data\", "
                                      f"or another template")
        if tpl == "cta":
            fixed_props.update(keyword=keyword, handle=str(video.get("handle", "@pehlaclick")),
                               services=str(video.get("services", "Mobile App · Web & SaaS · AI Automation")),
                               slogan=str(video.get("slogan", "Business ka dhindora, online!")))
            if not re.search(re.escape(keyword), tts, re.IGNORECASE):
                rep.errors.append(f"{path}.tts: the CTA line must say DM कीजिए {keyword}")

        out_scenes.append({"id": sid, "template": tpl, "badge": badge, "seconds": estimate_seconds(tts),
                           "tts": tts, "props": fixed_props})

    from collections import Counter
    for tpl_name, count in Counter(s.get("template") for s in out_scenes).items():
        if count > 2 and tpl_name in TEMPLATES:
            rep.warnings.append(f"template \"{tpl_name}\" is used {count} times; a mix of templates looks better")

    lo_w, hi_w = int(pcfg.get("min_words", 90)), int(pcfg.get("max_words", 280))
    if total_words and not lo_w <= total_words <= hi_w:
        rep.errors.append(f"voice lines total {total_words} words; aim for 150-230 (allowed {lo_w}-{hi_w})")
    elif total_words and not 140 <= total_words <= 240:
        rep.warnings.append(f"voice lines total {total_words} words (ideal 150-230, about 60-95 seconds)")

    # topic check: every scene must be about the script, never about an example from the prompt
    if script or source_text:
        ref = reference_keys(script, source_text, BRAND_REFERENCE)
        hint = topic_hint(script) or "the ad script's topic"
        for i in off_topic_scenes(out_scenes, ref):
            rep.errors.append(f"scenes[{i}] is off topic: none of its words appear in the ad script. "
                              f"Rewrite this scene about the script's topic ({hint}) using the script's own facts")

    # invented offers: an offer word may only appear if the script or source has it
    known_text = f"{script} {source_text}".lower()
    offer_texts = list(_iter_text([{"tts": s.get("tts", ""), "props": s.get("props", {})} for s in out_scenes], "scenes"))
    offer_texts.append(("caption", str(plan.get("caption") or "")))
    for path, text in offer_texts:
        for word in OFFER_WORDS:
            if re.search(rf"\b{word}\b", text, re.IGNORECASE) and word not in known_text:
                rep.errors.append(f"{path}: \"{word}\" is an offer the script does not make; remove it (\"{text}\")")

    # remake rule + banned terms, over every on-screen string, voice line, caption
    reuse = bool(video.get("reuse_source_facts", True))
    terms = source_terms(source_text) if source_text else {"numbers": [], "names": []}
    if reuse:
        terms["numbers"] = []   # the source is the user's own reel: its facts and numbers may stay
    texts = list(_iter_text([{"tts": s.get("tts", ""), "props": s.get("props", {})} for s in out_scenes], "scenes"))
    texts += [("caption", str(plan.get("caption") or "")), ("title", str(plan.get("title") or ""))]
    for path, text in texts:
        squashed = re.sub(r"\s+", "", text.lower())
        for b in banned:
            if b and re.sub(r"\s+", "", b) in squashed:
                rep.errors.append(f"{path}: must not mention \"{b}\" (old brand)")
        digits = re.sub(r"[,\s]", "", text)
        for n in terms["numbers"]:
            if len(n) >= 4 and n in digits:
                rep.errors.append(f"{path}: reuses the number {n} from the source reel; use a different sample value")
        for name in terms["names"]:
            if re.search(rf"\b{re.escape(name)}\b", text) and name.lower() not in ("pehla", "click", "pehlaclick"):
                rep.warnings.append(f"{path}: \"{name}\" also appears in the source reel")

    hashtags = plan.get("hashtags") if isinstance(plan.get("hashtags"), list) else []
    tags = [t if str(t).startswith("#") else f"#{t}" for t in (str(h).strip().replace(" ", "") for h in hashtags) if t]
    for must in ("#PehlaClick", "#BusinessKaDhindora"):
        if must.lower() not in (t.lower() for t in tags):
            tags.append(must)
    fixed = {"title": str(plan.get("title") or "").strip(), "caption": str(plan.get("caption") or "").strip(),
             "hashtags": tags[:10], "scenes": out_scenes}
    if not fixed["caption"]:
        rep.warnings.append("caption: missing (post_caption.txt will use the title)")
    return fixed, rep


# --------------------------------------------------------------------------- prompt
class PlanPrompt:
    def __init__(self, cfg: dict):
        pcfg = cfg.get("planner", {})
        self.prompt = scriptgen.load_prompt(PROMPTS_DIR, pcfg.get("prompt", "scene_plan"), pcfg.get("prompt_version", "latest"))
        if SPLIT not in self.prompt.text:
            raise SystemExit(f"{self.prompt.path} must contain a line '{SPLIT}' between the system and user parts.")
        self.cfg = cfg

    def variables(self, script: str, source_text: str) -> dict:
        video = self.cfg.get("video", {})
        pcfg = self.cfg.get("planner", {})
        terms = source_terms(source_text) if source_text else {"numbers": [], "names": []}
        reuse = bool(video.get("reuse_source_facts", True))
        avoid = [*terms["names"][:25], *([] if reuse else terms["numbers"][:25]), *video.get("banned_terms", [])]
        facts = ("Keep the script's real facts and numbers (they are the client's own); use invented sample data "
                 "only for demo screens such as app lists or chats." if reuse else
                 "This is a remake of someone else's reel: use NEW numbers and names everywhere, never the source's.")
        brand = (f"Brand: {BRAND_SCREEN} (spoken: {BRAND_TTS}), a software company that builds "
                 f"{video.get('services', 'Mobile App · Web & SaaS · AI Automation')} for startups, businesses and entrepreneurs. "
                 f"Instagram handle {video.get('handle', '@pehlaclick')}. Call to action: DM \"{video.get('cta_keyword', 'DHINDORA')}\". "
                 f"Slogan: \"{video.get('slogan', 'Business ka dhindora, online!')}\" "
                 f"(in tts write it \"{video.get('slogan_tts', SLOGAN_TTS)}\").")
        return {
            "TEMPLATES": templates_doc(),
            "BRAND": brand,
            "KEYWORD": str(video.get("cta_keyword", "DHINDORA")),
            "SCENES_MIN": str(pcfg.get("min_scenes", 7)),
            "SCENES_MAX": str(pcfg.get("max_scenes", 12)),
            "SCRIPT": script.strip(),
            "AVOID": ", ".join(avoid) if avoid else "(nothing)",
            "FACTS": facts,
            "TOPIC": topic_hint(script) or "(see the script)",
        }

    def messages(self, script: str, source_text: str) -> list[dict]:
        text = self.prompt.render(**self.variables(script, source_text))
        system, user = text.split(SPLIT, 1)
        return [{"role": "system", "content": system.strip()}, {"role": "user", "content": user.strip()}]

    def repair_messages(self, script: str, source_text: str, previous: str, errors: list[str]) -> list[dict]:
        """Errors + the previous JSON, without the script, to save tokens."""
        system = self.messages(script, source_text)[0]
        listed = "\n".join(f"- {e}" for e in errors[:40])
        topic = topic_hint(script)
        user = (f"Your scene plan JSON has these problems:\n{listed}\n\n"
                f"Fix every problem and return the complete corrected JSON object only. Keep everything else the same. "
                f"Every scene must stay about this topic: {topic}. The examples in the instructions are format examples "
                f"only; never copy their words.\n\n"
                f"JSON:\n{previous}")
        return [system, {"role": "user", "content": user}]


# --------------------------------------------------------------------------- script conversion
CONVERT_SYSTEM = """You convert short Hinglish texts between scripts and return JSON only: {"items": {"<key>": "<converted text>"}}, with exactly the keys you were given.
- Keys starting with V (voice lines): Hindi words in Devanagari, English words in English letters, numbers as words, brand as पहला क्लिक, ALL-CAPS keywords unchanged. Hindi words already in English letters must become Devanagari too. Patterns: "Ab har kaam ka hisaab ek app mein" -> "अब हर काम का हिसाब एक app में"; "Phone pe sab clear. DM कीजिए XYZ" -> "Phone पे सब clear. DM कीजिए XYZ"
- Keys starting with S (screen text): Roman Hinglish, English letters only, same length or shorter, keep *star* marks. Pattern: "हर काम का *हिसाब*" -> "Har kaam ka *hisaab*"
Convert only the script; keep every word's meaning and the text's topic. Never copy the pattern examples. Do not add anything."""


def _screen_strings(obj, path: list):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _screen_strings(v, path + [k])
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _screen_strings(v, path + [i])


def _set_path(obj, path: list, value) -> None:
    for k in path[:-1]:
        obj = obj[k]
    obj[path[-1]] = value


def wrong_script_items(raw: dict) -> dict:
    """{key: (setter path, text)} for voice lines without Devanagari or with Hindi words in English letters,
    and screen text with Devanagari."""
    items = {}
    scenes = raw.get("scenes") if isinstance(raw, dict) else None
    if not isinstance(scenes, list):
        return items
    for i, s in enumerate(scenes):
        if not isinstance(s, dict):
            continue
        tts = s.get("tts")
        if isinstance(tts, str) and tts.strip() and (not DEVANAGARI_RE.search(tts) or roman_hindi_words(tts)):
            items[f"V{len(items)}"] = (["scenes", i, "tts"], tts)
        if isinstance(s.get("props"), dict):
            for path, text in _screen_strings(s["props"], ["scenes", i, "props"]):
                if DEVANAGARI_RE.search(text):
                    items[f"S{len(items)}"] = (path, text)
    return items


def convert_scripts(client, raw: dict) -> int:
    """Fix voice lines / screen text written in the wrong script with one small request. Returns items fixed."""
    items = wrong_script_items(raw)
    if not items:
        return 0
    user = json.dumps({k: text for k, (_, text) in items.items()}, ensure_ascii=False, indent=0)
    # The answer is about as long as the question (Devanagari takes more tokens than Roman). A small limit
    # keeps this side request from using up Groq's per-minute token allowance (Groq counts the limit).
    max_tokens = min(4000, 300 + sum(len(text) for _, text in items.values()))
    res = client.chat([{"role": "system", "content": CONVERT_SYSTEM}, {"role": "user", "content": user}],
                      json_mode=True, max_tokens=max_tokens)
    out = llm.parse_json(res.text)
    out = out.get("items", out) if isinstance(out, dict) else {}
    fixed = 0
    for k, (path, _) in items.items():
        new = out.get(k)
        if isinstance(new, str) and new.strip():
            if k.startswith("V") and DEVANAGARI_RE.search(new):
                new = devanagari_for_roman_hindi(new)[0]   # a word or two the model left in English letters
            ok = (DEVANAGARI_RE.search(new) and not roman_hindi_words(new)) if k.startswith("V") else not DEVANAGARI_RE.search(new)
            if ok:
                _set_path(raw, path, " ".join(new.split()))
                fixed += 1
    return fixed


# --------------------------------------------------------------------------- generation
def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


STRUCTURE_ERRORS = ("top level", "scenes:", "scenes[0]: the first", "scenes[last]:", "voice lines total")


def plan_badness(errors: list[str]) -> int:
    """How far a plan is from usable. A wrong scene count or voice length outweighs a few long titles,
    so a 2-scene plan never beats an 11-scene plan that only needs small fixes."""
    return sum(10 if e.startswith(STRUCTURE_ERRORS) else 1 for e in errors)


def make_plan(folder: Path, cfg: dict, script: str, source_text: str, clients: list, force: bool = False) -> str:
    """Write <folder>/video_plan.json. Returns 'done' or 'skipped'. Raises when no backend
    produced a valid plan (the last attempt is kept as video_plan.rejected.json)."""
    out, meta_path = folder / PLAN_FILE, folder / META_FILE
    pp = PlanPrompt(cfg)
    inputs_sha = _sha(json.dumps([pp.prompt.sha256, script, source_text, cfg.get("video", {}), cfg.get("planner", {})],
                                 sort_keys=True, ensure_ascii=False, default=str))
    if out.is_file() and meta_path.is_file() and not force:
        if json.loads(meta_path.read_text(encoding="utf-8")).get("inputs_sha256") == inputs_sha:
            log.info("  Skipped: %s is up to date", PLAN_FILE)
            return "skipped"
        log.info("  Script, prompt or settings changed since %s was made. Regenerating.", PLAN_FILE)

    rounds = int(cfg.get("planner", {}).get("repair_rounds", 3))
    attempts: list[dict] = []
    previous_raw, previous_errors = None, None
    best: tuple[int, dict, object, list] | None = None   # (badness, raw plan, result, errors) of the closest attempt
    started = time.monotonic()
    for client in clients:
        ok, why = client.available()
        if not ok:
            log.info("  Skipping %s: %s", client.backend, why)
            attempts.append({"backend": client.backend, "skipped": why})
            continue
        for rnd in range(rounds + 1):
            if previous_raw is not None and previous_errors:
                msgs = pp.repair_messages(script, source_text, previous_raw, previous_errors)
                kind = "repair"
            else:
                msgs = pp.messages(script, source_text)
                kind = "plan"
            log.info("  Scene plan: %s via %s (%s) ...", kind, client.backend, client.model)
            try:
                res = client.chat(msgs, json_mode=True)
            except (llm.BudgetExceeded, llm.RateLimited) as e:
                log.warning("  %s unavailable: %s", client.backend, e)
                attempts.append({"backend": client.backend, "kind": kind, "error": str(e)})
                break   # next backend
            except llm.LLMError as e:
                log.warning("  %s failed: %s", client.backend, e)
                attempts.append({"backend": client.backend, "kind": kind, "error": str(e)})
                if client.backend == "groq" and getattr(client, "disabled_reason", ""):
                    break
                continue  # counts as a round; try again
            entry = {"backend": res.backend, "model": res.model, "kind": kind, "tokens": res.usage.get("total_tokens"),
                     "finish_reason": res.finish_reason}
            try:
                raw_plan = llm.parse_json(res.text)
            except (ValueError, json.JSONDecodeError) as e:
                entry["errors"] = [f"output is not valid JSON ({e}); return one JSON object only"]
                attempts.append(entry)
                if best is not None:   # repair the closest plan rather than the broken output
                    previous_raw, previous_errors = json.dumps(best[1], ensure_ascii=False), best[3]
                else:
                    previous_raw, previous_errors = res.text[:12000], entry["errors"]
                log.info("  Not valid JSON; asking for a repair.")
                continue
            plan, rep = validate(raw_plan, cfg, source_text, script=script)
            if any("Devanagari" in e for e in rep.errors):
                try:
                    n = convert_scripts(client, raw_plan)
                    if n:
                        log.info("  Converted %d line(s) written in the wrong script.", n)
                        entry["script_conversions"] = n
                        plan, rep = validate(raw_plan, cfg, source_text, script=script)
                except (llm.LLMError, ValueError, json.JSONDecodeError) as e:
                    log.info("  Script conversion failed (%s); the model will repair instead.", e)
            entry.update(rep.as_dict())
            attempts.append(entry)
            if best is None or plan_badness(rep.errors) < best[0]:
                best = (plan_badness(rep.errors), raw_plan, res, rep.errors)
            if rep.ok:
                _write(out, meta_path, plan, rep, res, pp, inputs_sha, attempts, started)
                for w in rep.warnings:
                    log.info("  note: %s", w)
                log.info("  Done: %s (%d scenes, %s, %d attempt(s))", out.name, len(plan["scenes"]), res.backend, len(attempts))
                return "done"
            log.info("  %d problem(s) in the plan (round %d): %s", len(rep.errors), rnd + 1, "; ".join(rep.errors[:3]))
            # Repair from the closest plan so far: a repair that made it worse (a weaker fallback model
            # returning 2 scenes for 11) must not be the starting point of the next round.
            if plan_badness(rep.errors) > best[0]:
                log.info("  That repair made the plan worse; the next round repairs the closest plan so far.")
            previous_raw = json.dumps(best[1], ensure_ascii=False)
            previous_errors = best[3]

    if best is not None:
        plan, rep = validate(best[1], cfg, source_text, lenient=True, script=script)
        if rep.ok:
            log.warning("  Using the closest plan with last-resort fixes (see fixes and warnings in %s).", META_FILE)
            attempts.append({"kind": "lenient", "fixes": rep.fixes, "warnings": rep.warnings})
            _write(out, meta_path, plan, rep, best[2], pp, inputs_sha, attempts, started)
            return "done"
    if previous_raw:
        (folder / "video_plan.rejected.json").write_text(previous_raw, encoding="utf-8")
    meta_path.write_text(json.dumps({"failed": True, "attempts": attempts}, indent=2, ensure_ascii=False), encoding="utf-8")
    raise RuntimeError("No backend produced a valid scene plan. See video_plan.meta.json"
                       + (" and video_plan.rejected.json" if previous_raw else ""))


def _write(out: Path, meta_path: Path, plan: dict, rep: Report, res, pp: PlanPrompt, inputs_sha: str,
           attempts: list, started: float) -> None:
    out.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    meta = {
        "prompt_file": f"prompts/{pp.prompt.name}/{pp.prompt.path.name}",
        "prompt_sha256": pp.prompt.sha256,
        "inputs_sha256": inputs_sha,
        "backend": res.backend, "model": res.model,
        "scenes": len(plan["scenes"]),
        "words": sum(word_count(s["tts"]) for s in plan["scenes"]),
        "warnings": rep.warnings, "fixes": rep.fixes,
        "attempts": attempts,
        "seconds": round(time.monotonic() - started, 1),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (out.parent / "video_plan.rejected.json").unlink(missing_ok=True)


def load_plan(folder: Path) -> dict:
    return json.loads((folder / PLAN_FILE).read_text(encoding="utf-8"))
