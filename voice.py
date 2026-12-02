"""Voiceover stage for the Remotion video.

Reads a voiceover JSON, makes one audio clip per scene with the provider set in config.yaml
(voice: section), measures each clip, and writes a timing JSON so every scene in the video
lasts as long as its voice line.

Usage:  python voice.py            -> clinic video (video/voiceover.json)
        python voice.py pehla      -> PehlaClick video (video/voiceover_pehla.json)
        python voice.py clinic_pehla system cta   -> redo only those scenes, keep the rest
        python voice.py --job output/<job> [scene ids]  -> a dynamic job folder (autopilot.py):
                                       voiceover.json -> audio/*.mp3, timing.json, voice_qa.json

Providers:
  jugnu       local open model (Jugnu Pocket TTS, Hindi/English/Hinglish). Clones the voice in
              voice.jugnu_reference (5-15 s clean WAV of a voice you have consent to use).
  edge        free Microsoft neural voices (hi-IN-MadhurNeural / hi-IN-SwaraNeural). Needs internet.
  elevenlabs  paid, best quality. Needs ELEVENLABS_API_KEY in the environment or in .env.
  none        no voice; scenes use the 'seconds' values from the voiceover JSON.

Voice QA (voice.qa: true, Jugnu only): Whisper reads each clip back and the text is compared
with the script line (consonant outline, so Hindi/English spelling differences don't count).
A clip below voice.qa_threshold is regenerated up to voice.qa_retries times and the best take
is kept. Results go to voice_qa.json next to the timing file.
"""

from __future__ import annotations

import asyncio
import difflib
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import yaml

from llm import env_key

ROOT = Path(__file__).resolve().parent
VIDEO = ROOT / "video"
AUDIO_DIR = VIDEO / "public" / "audio"

DEFAULTS = {
    "provider": "edge",
    "edge_voice": "hi-IN-MadhurNeural",
    "edge_rate": "+8%",
    "elevenlabs_voice_id": "",
    "elevenlabs_model": "eleven_v4_turbo",
    "jugnu_model": "lite",  # lite (89M, fastest) | base (165M, better)
    "jugnu_reference": "voices/my_voice.wav",
    "jugnu_temperature": None,
    "jugnu_speed": 1.0,  # 1.15 = 15% faster, pitch unchanged
    "pad_seconds": 0.6,  # silence after each line before the next scene
    "min_seconds": 3.0,
    "qa": False,  # Whisper read-back check (Jugnu only)
    "qa_model": "small",
    "qa_threshold": 0.70,  # best of 3 read-backs: good clips 0.76-0.96, garbled 0.64 (33 clips, 2026-11-28)
    "qa_retries": 3,
    "qa_fallback": "none",  # none | edge: use the Microsoft voice for a line that never passes
}


def load_cfg() -> dict:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")) or {}
    out = {**DEFAULTS, **(cfg.get("voice") or {})}
    out["_models_dir"] = str(cfg.get("models_dir") or "models")
    return out


def duration(path: Path) -> float:
    out = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(out.stdout.strip())


async def edge_tts(text: str, out: Path, cfg: dict) -> None:
    import edge_tts

    await edge_tts.Communicate(text, cfg["edge_voice"], rate=cfg["edge_rate"]).save(
        str(out)
    )


def elevenlabs_tts(text: str, out: Path, cfg: dict) -> None:
    key = env_key("ELEVENLABS_API_KEY")
    if not key or not cfg["elevenlabs_voice_id"]:
        sys.exit(
            "ElevenLabs needs ELEVENLABS_API_KEY (environment or .env) and voice.elevenlabs_voice_id in config.yaml."
        )
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['elevenlabs_voice_id']}?output_format=mp3_44100_128",
        data=json.dumps(
            {"text": text, "model_id": cfg["elevenlabs_model"], "language_code": "hi"}
        ).encode(),
        headers={
            "xi-api-key": key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        out.write_bytes(r.read())


SENTENCE_GAP_SECONDS = 0.18
_SENTENCE_END = re.compile(r"(?<=[।॥.!?…])\s+")


def split_sentences(text: str) -> list[str]:
    """Split a voice line after । ॥ . ! ? … ; the danda becomes '.' so Jugnu sees a sentence end."""
    out = []
    for s in _SENTENCE_END.split(" ".join(text.split())):
        s = s.strip().replace("।", ".").replace("॥", ".")
        if re.search(r"\w", s):
            out.append(s)
    return out or [text.strip()]


# Common Hindi words as they look in Roman Hinglish, with their Devanagari spelling. Jugnu reads Roman
# text with English sounds: "Har mahine ek kaam apne haath se" came out as "हार महाइन एक कैम अपने हैत सी"
# (facebook_1120975534091295). Everyday English words are left out (no "me", "to", "so", "par", "jab",
# "tab", "hi", "the"); the few that are both, see AMBIGUOUS_ROMAN_HINDI.
ROMAN_HINDI = {
    "aap": "आप", "aapka": "आपका", "aapke": "आपके", "aapki": "आपकी", "aapko": "आपको",
    "apna": "अपना", "apne": "अपने", "apni": "अपनी", "hum": "हम", "humara": "हमारा", "hamara": "हमारा",
    "mera": "मेरा", "meri": "मेरी", "mere": "मेरे", "tera": "तेरा", "tumhara": "तुम्हारा",
    "ka": "का", "ke": "के", "ki": "की", "ko": "को", "se": "से", "mein": "में", "hai": "है", "hain": "हैं",
    "tha": "था", "thi": "थी", "hoga": "होगा", "hogi": "होगी", "hota": "होता", "hoti": "होती", "hote": "होते",
    "ho": "हो", "hua": "हुआ", "hui": "हुई",
    "aur": "और", "ya": "या", "lekin": "लेकिन", "toh": "तो", "bhi": "भी", "sirf": "सिर्फ", "bas": "बस",
    "nahi": "नहीं", "nahin": "नहीं", "mat": "मत", "kya": "क्या", "kyun": "क्यों", "kyon": "क्यों",
    "kaise": "कैसे", "kab": "कब", "kahan": "कहाँ", "kaun": "कौन", "kitna": "कितना", "kitne": "कितने",
    "kitni": "कितनी",
    "yeh": "यह", "ye": "ये", "woh": "वो", "wo": "वो", "yahan": "यहाँ", "wahan": "वहाँ", "abhi": "अभी",
    "phir": "फिर", "sab": "सब", "kuch": "कुछ", "koi": "कोई", "bahut": "बहुत", "zyada": "ज़्यादा", "kam": "कम",
    "ek": "एक", "do": "दो", "teen": "तीन", "char": "चार", "paanch": "पाँच",
    "har": "हर", "din": "दिन", "raat": "रात", "roz": "रोज़", "mahine": "महीने", "mahina": "महीना",
    "saal": "साल", "hafte": "हफ़्ते", "shaam": "शाम", "subah": "सुबह",
    "kaam": "काम", "haath": "हाथ", "paisa": "पैसा", "paise": "पैसे", "log": "लोग", "logon": "लोगों",
    "dukaan": "दुकान", "grahak": "ग्राहक", "maal": "माल", "faisla": "फ़ैसला", "hisaab": "हिसाब",
    "karo": "करो", "karein": "करें", "kariye": "करिए", "kijiye": "कीजिए", "kijiyega": "कीजिएगा",
    "karna": "करना", "karte": "करते", "karta": "करता", "karti": "करती", "kar": "कर", "dein": "दें",
    "dena": "देना", "dijiye": "दीजिए", "lo": "लो", "lijiye": "लीजिए",
    "chahiye": "चाहिए", "milega": "मिलेगा", "milegi": "मिलेगी", "milta": "मिलता", "milti": "मिलती",
    "chalega": "चलेगा", "chalta": "चलता", "chalti": "चलती", "ruk": "रुक", "ruka": "रुका", "rukta": "रुकता",
    "nikal": "निकल", "nikalo": "निकालो", "nikaal": "निकाल",
    "upar": "ऊपर", "andar": "अंदर", "bahar": "बाहर", "saath": "साथ", "bina": "बिना", "liye": "लिए",
    "wala": "वाला", "wale": "वाले", "wali": "वाली",
}
ROMAN_HINDI_WORDS = frozenset(ROMAN_HINDI)
# Also English words ("Log in", "to-do list", "Do it"): Hindi only when a neighbouring word is Hindi
# and the next word is not one that makes it English.
AMBIGUOUS_ROMAN_HINDI = frozenset("do log mat char din hum ho lo bas".split())
_ENGLISH_AFTER = frozenset("in out on off up it you your my not the this that list file files book".split())
_WORD_RE = re.compile(r"[A-Za-z]+|[ऀ-ॣ०-ॿ]+")   # Latin or Devanagari words, not the danda
_DEVANAGARI_RE = re.compile(r"[ऀ-ॿ]")


def _hindi_neighbour(word: str) -> bool:
    low = word.lower()
    return bool(_DEVANAGARI_RE.search(word)) or (low in ROMAN_HINDI_WORDS and low not in AMBIGUOUS_ROMAN_HINDI)


def _roman_hindi_matches(text: str) -> list[re.Match]:
    words = list(_WORD_RE.finditer(text))
    found = []
    for i, m in enumerate(words):
        w = m.group()
        low = w.lower()
        if low not in ROMAN_HINDI_WORDS or (len(w) > 1 and w.isupper()):
            continue
        if low in AMBIGUOUS_ROMAN_HINDI:
            prev = words[i - 1].group() if i else ""
            nxt = words[i + 1].group() if i + 1 < len(words) else ""
            if nxt.lower() in _ENGLISH_AFTER or not (_hindi_neighbour(prev) or _hindi_neighbour(nxt)):
                continue
        found.append(m)
    return found


def roman_hindi_words(text: str) -> list[str]:
    """Hindi words written in English letters in a voice line (the voice model mispronounces them).
    ALL-CAPS words such as the DM keyword are left alone."""
    return [m.group() for m in _roman_hindi_matches(text)]


def devanagari_for_roman_hindi(text: str) -> tuple[str, list[str]]:
    """Write the words roman_hindi_words() finds in Devanagari. Returns (new text, words changed).
    Other Hindi words in English letters (not in ROMAN_HINDI) stay as they are."""
    matches = _roman_hindi_matches(text)
    if not matches:
        return text, []
    parts, last = [], 0
    for m in matches:
        parts += [text[last:m.start()], ROMAN_HINDI[m.group().lower()]]
        last = m.end()
    parts.append(text[last:])
    return "".join(parts), [m.group() for m in matches]


class JugnuVoice:
    """Loads the model and the cloned voice once, then speaks each line."""

    def __init__(self, cfg: dict):
        import warnings

        warnings.filterwarnings("ignore", message=".*symlinks.*")
        from jugnu_tts import Jugnu

        ref = Path(cfg["jugnu_reference"])
        ref = ref if ref.is_absolute() else ROOT / ref
        if not ref.exists():
            sys.exit(
                f"Jugnu needs a reference clip: put 5-15 s of clean speech at {ref} "
                "(or set voice.jugnu_reference in config.yaml)."
            )
        print(f"  loading Jugnu '{cfg['jugnu_model']}' and cloning {ref.name} ...")
        self.tts = Jugnu(cfg["jugnu_model"], temperature=cfg["jugnu_temperature"])
        self.voice = self.tts.clone(ref)
        self.speed = float(cfg["jugnu_speed"])

    def speak(self, text: str, out: Path) -> None:
        """One model call per sentence. Jugnu only splits at . ! ? (not the Hindi danda), so a long
        Hindi line reached its 50-token chunk limit and could skip words (facebook_1120975534091295).
        """
        import numpy as np
        from jugnu_tts.api import _write_wav

        wav = out.with_suffix(".wav")
        gap = np.zeros(
            int(self.tts.sample_rate * SENTENCE_GAP_SECONDS), dtype=np.float32
        )
        parts = []
        for sent in split_sentences(text):
            if parts:
                parts.append(gap)
            parts.append(self.tts.speak(sent, self.voice).astype(np.float32))
        _write_wav(wav, np.concatenate(parts), self.tts.sample_rate)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(wav),
                "-af",
                f"atempo={self.speed},loudnorm=I=-16:TP=-1.5",
                "-ar",
                "44100",
                "-b:a",
                "160k",
                str(out),
            ],
            check=True,
        )
        wav.unlink()


# --------------------------------------------------------------------------- QA
QA_LEAD_SECONDS = (
    0.0,
    0.6,
    1.0,
)  # silence before a clip, one Whisper read-back each, until one passes
FOREIGN_RE = re.compile(r"[^ऀ-ॿ -~‘-”।॥…₹]")


def skeleton(text: str) -> str:
    """Consonant outline of Hinglish text in either script, so "deadline" and "धेलायन" look alike."""
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate

    s = transliterate(text, sanscript.DEVANAGARI, sanscript.ITRANS).lower()
    s = re.sub(r"[^a-z]+", "", s)
    for a, b in (
        ("ph", "f"),
        ("sh", "s"),
        ("ch", "c"),
        ("w", "v"),
        ("z", "j"),
        ("q", "k"),
        ("x", "ks"),
        ("ck", "k"),
    ):
        s = s.replace(a, b)
    s = re.sub(r"([bcdgjkpt])h", r"\1", s)
    s = re.sub(r"[aeiou]", "", s)
    return re.sub(r"(.)\1+", r"\1", s)


def similarity(said: str, heard: str) -> float:
    score = difflib.SequenceMatcher(None, skeleton(said), skeleton(heard)).ratio()
    if (
        len(FOREIGN_RE.findall(heard)) > 2
    ):  # Whisper writes junk characters for garbled audio
        score = min(score, 0.5)
    return round(score, 3)


class WhisperQA:
    def __init__(self, cfg: dict):
        import torch
        import whisper

        models = Path(cfg["_models_dir"])
        models = models if models.is_absolute() else ROOT / models
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"  loading Whisper '{cfg['qa_model']}' for the voice check ...")
        self.model = whisper.load_model(
            cfg["qa_model"], device=self.device, download_root=str(models)
        )
        self.threshold = float(cfg["qa_threshold"])

    def check(self, clip: Path, said: str) -> tuple[float, str]:
        """Best of up to 3 read-backs. Whisper itself is unreliable on short Hinglish clips: the same good clip
        can come back whole, with its first half missing, or as one word repeated (found on
        facebook_1111097811524462). A good clip passes at least one read-back; a garbled one fails them all.
        """
        import numpy as np
        import whisper

        audio = whisper.load_audio(str(clip))
        best = (-1.0, "")
        for lead in QA_LEAD_SECONDS:
            x = np.concatenate(
                [
                    np.zeros(int(whisper.audio.SAMPLE_RATE * lead), dtype=audio.dtype),
                    audio,
                ]
            )
            heard = self.model.transcribe(x, language="hi", fp16=self.device == "cuda")[
                "text"
            ].strip()
            score = similarity(said, heard)
            if score > best[0]:
                best = (score, heard)
            if best[0] >= self.threshold:
                break
        return best


# --------------------------------------------------------------------------- main
def make_voiceover(
    scenes: list[dict],
    audio_dir: Path,
    timing_file: Path,
    cfg: dict,
    only: set[str] | None = None,
    qa_file: Path | None = None,
) -> dict:
    """Make one clip per scene and write the timing file. Returns {scene id: seconds}."""
    provider = cfg["provider"]
    only = only or set()
    if provider == "none":
        timing_file.write_text(
            json.dumps({"audio": False, "scenes": {}}, indent=2), encoding="utf-8"
        )
        print("Voice: none. Scenes use the default lengths.")
        return {}
    if provider not in ("jugnu", "edge", "elevenlabs"):
        sys.exit(
            f"Unknown voice.provider '{provider}' in config.yaml (jugnu | edge | elevenlabs | none)."
        )

    audio_dir.mkdir(parents=True, exist_ok=True)
    timing: dict[str, float] = {}
    if only and timing_file.exists():
        timing = json.loads(timing_file.read_text(encoding="utf-8")).get("scenes", {})
    qa_report: dict = {}
    if qa_file and only and qa_file.exists():
        qa_report = json.loads(qa_file.read_text(encoding="utf-8"))
    jugnu = JugnuVoice(cfg) if provider == "jugnu" else None
    qa = WhisperQA(cfg) if (provider == "jugnu" and cfg["qa"]) else None
    retries = int(cfg["qa_retries"]) if qa else 0

    def speak(text: str, out: Path, prov: str) -> None:
        if prov == "edge":
            asyncio.run(edge_tts(text, out, cfg))
        elif prov == "jugnu":
            jugnu.speak(text, out)
        else:
            elevenlabs_tts(text, out, cfg)

    for s in scenes:
        if only and s["id"] not in only:
            continue
        out = audio_dir / f"{s['id']}.mp3"
        print(f"  [{provider}] {s['id']}")
        # Jugnu reads Hindi in English letters with English sounds, so speak those words in Devanagari.
        text, roman = devanagari_for_roman_hindi(s["tts"])
        if roman:
            print(f"    Hindi in English letters spoken as Devanagari: {', '.join(roman)}")
        speak(text, out, provider)
        if qa:
            best_score, heard = qa.check(out, text)
            best = out.with_name(f"{s['id']}.best.mp3")
            out.replace(best)
            tries = 1
            while best_score < qa.threshold and tries <= retries:
                print(
                    f"    voice check {best_score:.2f} < {qa.threshold:.2f}; take {tries + 1} ..."
                )
                speak(text, out, provider)
                score, h = qa.check(out, text)
                tries += 1
                if score > best_score:
                    best_score, heard = score, h
                    out.replace(best)
                else:
                    out.unlink()
            best.replace(out)
            entry = {
                "score": best_score,
                "takes": tries,
                "heard": heard,
                "said": text,
                "passed": best_score >= qa.threshold,
            }
            if roman:
                entry["roman_hindi_converted"] = roman
            if not entry["passed"] and cfg["qa_fallback"] == "edge":
                asyncio.run(edge_tts(text, out, cfg))
                entry["fallback"] = "edge"
            qa_report[s["id"]] = entry
            print(
                f"    voice check {best_score:.2f} ({tries} take{'s' if tries > 1 else ''})"
                + ("" if entry["passed"] else "  << still below threshold; listen to this one")
            )
        timing[s["id"]] = round(
            max(cfg["min_seconds"], duration(out) + cfg["pad_seconds"]), 2
        )

    timing_file.write_text(
        json.dumps({"audio": True, "provider": provider, "scenes": timing}, indent=2),
        encoding="utf-8",
    )
    if qa_file and qa_report:
        qa_file.write_text(
            json.dumps(qa_report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    print(f"Voice done: {len(timing)} clips, {sum(timing.values()):.1f}s total.")
    return timing


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass
    cfg = load_cfg()
    args = sys.argv[1:]
    if args and args[0] == "--job":
        if len(args) < 2:
            sys.exit("Usage: python voice.py --job <job folder> [scene ids]")
        job = Path(args[1]).resolve()
        scenes = json.loads((job / "voiceover.json").read_text(encoding="utf-8"))[
            "scenes"
        ]
        make_voiceover(
            scenes,
            job / "audio",
            job / "timing.json",
            cfg,
            set(args[2:]),
            job / "voice_qa.json",
        )
        return
    # hand-built reels: same paths as before (the QA check runs too when voice.qa is true)
    name = args[0] if args else ""
    suffix = f"_{name}" if name else ""
    scenes = json.loads(
        (VIDEO / f"voiceover{suffix}.json").read_text(encoding="utf-8")
    )["scenes"]
    make_voiceover(
        scenes,
        AUDIO_DIR / name if name else AUDIO_DIR,
        VIDEO / "src" / f"timing{suffix}.json",
        cfg,
        set(args[1:]),
    )


if __name__ == "__main__":
    main()
