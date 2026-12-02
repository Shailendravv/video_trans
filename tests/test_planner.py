"""Validator and prompt tests for planner.py. Run: .venv\\Scripts\\python -m pytest tests"""

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import llm  # noqa: E402
import planner  # noqa: E402

SAMPLE = json.loads(
    (ROOT / "video" / "src" / "dynamic" / "sample_plan.json").read_text(
        encoding="utf-8"
    )
)
CFG = {
    "video": {
        "cta_keyword": "DHINDORA",
        "handle": "@pehlaclick",
        "banned_terms": ["Engineer Code Wala", "engineercodewala"],
    },
    "planner": {
        "min_scenes": 7,
        "max_scenes": 12,
        "prompt": "scene_plan",
        "prompt_version": "latest",
    },
}


def good():
    return {
        "title": "AI chatbot for restaurants",
        "caption": "Orders miss? Ab nahi.",
        "hashtags": ["#Restaurant"],
        "scenes": copy.deepcopy(SAMPLE["scenes"]),
    }


def errors_of(plan, source=""):
    return planner.validate(plan, CFG, source)[1].errors


def test_sample_plan_is_valid():
    plan, rep = planner.validate(good(), CFG)
    assert rep.errors == []
    assert len(plan["scenes"]) == len(SAMPLE["scenes"])
    assert (
        "#PehlaClick" in plan["hashtags"] and "#BusinessKaDhindora" in plan["hashtags"]
    )


def test_digits_in_tts_spelled_out():
    p = good()
    p["scenes"][1]["tts"] = "आज 14 calls miss हुईं, ₹250 का order गया, AI 24/7 जवाब दे।"
    plan, rep = planner.validate(p, CFG)
    tts = plan["scenes"][1]["tts"]
    assert not any(c.isdigit() for c in tts)
    assert (
        "fourteen" in tts and "two hundred fifty रुपये" in tts and "चौबीसों घंटे" in tts
    )


def test_number_words():
    assert planner.number_words(37) == "thirty seven"
    assert planner.number_words(52300) == "fifty two thousand three hundred"


def test_slightly_long_text_is_a_warning():
    p = good()
    p["scenes"][1]["props"][
        "headline"
    ] = "Har taraf se *orders*, par jawab koi nahi"  # 39 chars
    p["scenes"][0]["props"]["line2"] = "Customer kabhi *wait* nahi karega"  # 33 of 34
    p["scenes"][0]["props"][
        "line1"
    ] = "Rush mein *orders miss* ho jaate hain, kyun?"  # 42 of 40
    plan, rep = planner.validate(p, CFG)
    assert rep.errors == [] and any("a little over" in w for w in rep.warnings)


def test_tts_needs_devanagari():
    p = good()
    p["scenes"][1]["tts"] = "Phone bajta rehta hai aur koi jawab nahi deta."
    assert any("Devanagari" in e for e in errors_of(p))


def test_unknown_template_rejected():
    p = good()
    p["scenes"][2]["template"] = "carousel"
    assert any("unknown" in e for e in errors_of(p))


def test_text_too_long_rejected():
    p = good()
    p["scenes"][0]["props"][
        "line1"
    ] = "Yeh ek bahut lamba headline hai jo screen par fit nahi hoga kabhi bhi"
    assert any("line1" in e and "max" in e for e in errors_of(p))


def test_first_hook_and_last_cta_required():
    p = good()
    p["scenes"] = p["scenes"][1:-1]
    errs = errors_of(p)
    assert any("first scene" in e for e in errs)
    assert any("last scene" in e for e in errs)


def test_scene_count_limits():
    p = good()
    p["scenes"] = [p["scenes"][0], p["scenes"][-1]]
    assert any("needs 7-12 scenes" in e for e in errors_of(p))


def test_list_length_limits():
    p = good()
    p["scenes"][1]["props"]["rows"] = p["scenes"][1]["props"]["rows"][:1]
    assert any("rows: needs 3-5" in e for e in errors_of(p))


def test_brand_spelling_autofixed():
    p = good()
    p["scenes"][5][
        "tts"
    ] = "इसीलिए Pehla Click। हम आपके restaurant के लिए app बनाते हैं।"
    p["scenes"][5]["props"]["headline"] = "Pehla Click hai aapka *digital staff*"
    plan, rep = planner.validate(p, CFG)
    assert rep.errors == []
    assert "पहला क्लिक" in plan["scenes"][5]["tts"]
    assert plan["scenes"][5]["props"]["headline"].startswith("PehlaClick")


def test_all_caps_autofixed_but_keyword_kept():
    p = good()
    p["scenes"][1]["props"]["headline"] = "Har taraf se *ORDERS*, jawab AI de"
    plan, rep = planner.validate(p, CFG)
    assert (
        plan["scenes"][1]["props"]["headline"] == "Har taraf se *Orders*, jawab AI de"
    )
    assert plan["scenes"][-1]["props"]["keyword"] == "DHINDORA"


def test_unbalanced_stars_autofixed():
    p = good()
    p["scenes"][1]["props"]["headline"] = "Har taraf se *orders, jawab koi nahi"
    plan, _ = planner.validate(p, CFG)
    assert "*" not in plan["scenes"][1]["props"]["headline"]


def test_cta_fields_filled_from_config():
    p = good()
    p["scenes"][-1]["props"] = {
        "line": "Aapka business, *hamari zimmedari*",
        "keyword": "FREE",
        "handle": "@other",
    }
    plan, rep = planner.validate(p, CFG)
    assert plan["scenes"][-1]["props"]["keyword"] == "DHINDORA"
    assert plan["scenes"][-1]["props"]["handle"] == "@pehlaclick"


def test_cta_line_must_say_keyword():
    p = good()
    p["scenes"][-1][
        "tts"
    ] = "अपने restaurant को digital बनाइए, और follow कीजिए पहला क्लिक।"
    assert any("DM कीजिए DHINDORA" in e for e in errors_of(p))


RESTAURANT_SCRIPT = (
    "Topic: AI chatbot for restaurants. Rush mein orders miss, phone bajta hai, WhatsApp messages unread, "
    "table booking, menu, customer wait, staff, UPI payment, feedback, ordering app, website, kitchen, "
    "paneer tikka, dal makhani, naan, chatbot reply"
)


def test_source_numbers_not_reused_for_someone_elses_reel():
    p = good()
    p["scenes"][6]["props"]["rows"][0]["sub"] = "₹52,300"
    cfg = copy.deepcopy(CFG)
    cfg["video"]["reuse_source_facts"] = False
    errs = planner.validate(
        p, cfg, "Is mahine ki kamai ₹52,300 hui aur 27 patients aaye."
    )[1].errors
    assert any("52300" in e for e in errs)


def test_own_reel_keeps_its_real_numbers():
    p = good()
    p["scenes"][6]["props"]["rows"][0]["sub"] = "₹52,300"
    errs = errors_of(p, source="Is mahine ki kamai ₹52,300 hui aur 27 patients aaye.")
    assert not any("52300" in e for e in errs)


def test_off_topic_scene_rejected():
    """The bug from facebook_1111097811524462: a restaurant hook in a machine-rental video."""
    script = (
        "Topic: Fleet management software for machine rental businesses. मशीन का रोज़ का हिसाब गायब, "
        "operator diary में घंटे लिखता है, site supervisor OTP से approve करे, diesel entry, fleet board, "
        "excavator, crane, billing WhatsApp पर, dashboard, service reminder, breakdown record"
    )
    p = good()  # the sample plan is about restaurants
    plan, rep = planner.validate(p, CFG, source_text="", script=script)
    off = [e for e in rep.errors if "off topic" in e]
    assert off and "Fleet management" in off[0]


def test_on_topic_plan_passes_topic_check():
    plan, rep = planner.validate(good(), CFG, script=RESTAURANT_SCRIPT)
    assert not [e for e in rep.errors if "off topic" in e]


def test_phonetic_keys_match_across_scripts():
    assert planner.phonetic("phone") == planner.phonetic("फोन")
    assert planner.phonetic("customers") == planner.phonetic("कस्टमर्स")
    assert planner.phonetic("dashboard") == planner.phonetic("डैशबोर्ड")


def test_topic_hint_reads_topic_line_not_heading():
    script = "### Topic and audience\n**Topic:** Fleet software for machine rental\n**Audience:** owners"
    assert planner.topic_hint(script) == "Fleet software for machine rental"


def test_latest_prompts_have_no_topic_examples():
    for name in ("scene_plan", "ad_script"):
        versions = planner.scriptgen.list_versions(planner.PROMPTS_DIR, name)
        text = (
            (planner.PROMPTS_DIR / name / f"{versions[-1]}.txt")
            .read_text(encoding="utf-8")
            .lower()
        )
        for word in ("restaurant", "clinic", "doctor", "patient", "order turant"):
            assert (
                word not in text
            ), f"{name}/{versions[-1]} contains the example word '{word}'"
    assert "restaurant" not in planner.CONVERT_SYSTEM.lower()


def test_banned_old_brand_rejected():
    p = good()
    p["caption"] = "Follow Engineer Code Wala for more"
    assert any("old brand" in e for e in errors_of(p))


def test_ids_made_unique():
    p = good()
    p["scenes"][2]["id"] = "pain"
    plan, _ = planner.validate(p, CFG)
    ids = [s["id"] for s in plan["scenes"]]
    assert len(ids) == len(set(ids))


def test_seconds_estimated_from_words():
    plan, _ = planner.validate(good(), CFG)
    assert all(4.0 <= s["seconds"] <= 11.0 for s in plan["scenes"])


def test_prompt_renders_all_placeholders():
    pp = planner.PlanPrompt(CFG)
    msgs = pp.messages("Script text here", "source with Ravi and 52300")
    assert msgs[0]["role"] == "system" and msgs[1]["role"] == "user"
    joined = msgs[0]["content"] + msgs[1]["content"]
    assert "{{" not in joined
    assert "pain_list" in joined and "Script text here" in joined and "Ravi" in joined


def test_repair_message_has_errors_and_json_but_not_script():
    pp = planner.PlanPrompt(CFG)
    script = "**Topic:** Fleet software\nSECRET SCRIPT BODY with every line of the ad"
    msgs = pp.repair_messages(
        script, "", '{"scenes": []}', ["scenes: needs 7-12 scenes, got 0"]
    )
    assert "needs 7-12" in msgs[1]["content"] and '{"scenes": []}' in msgs[1]["content"]
    assert "SECRET SCRIPT BODY" not in msgs[1]["content"]
    assert "Fleet software" in msgs[1]["content"]  # only the one-line topic is repeated


def test_parse_json_tolerates_fences_and_text():
    assert llm.parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert llm.parse_json('Here you go: {"a": {"b": 2}} done') == {"a": {"b": 2}}


def test_groq_budget_guard(tmp_path):
    ledger = llm.UsageLedger(tmp_path / "usage.json")
    ledger.add("m", 189_000)
    client = llm.GroqClient({"daily_token_budget": 190_000, "max_tokens": 4000}, ledger)
    client.key = "test"
    ok, why = client.available([{"role": "user", "content": "x" * 3000}])
    assert not ok and "budget" in why


def test_groq_without_key_unavailable(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    client = llm.GroqClient({}, llm.UsageLedger(tmp_path / "u.json"))
    client.key = ""
    assert client.available()[0] is False


def test_devanagari_on_screen_rejected():
    p = good()
    p["scenes"][1]["props"]["headline"] = "ऑर्डर इंस्टेंटली"
    assert any("English letters" in e for e in errors_of(p))


def test_lenient_trims_long_text():
    p = good()
    p["scenes"][6]["props"]["chips"][0]["text"] = "Instant reply always"
    assert any("chips[0].text" in e for e in errors_of(p))
    plan, rep = planner.validate(p, CFG, lenient=True)
    assert rep.errors == []
    assert len(plan["scenes"][6]["props"]["chips"][0]["text"]) <= 10


def test_lenient_fixes_devanagari_on_screen():
    # Local model kept writing a long CTA line with a Devanagari tail; repair rounds never fixed it.
    p = good()
    p["scenes"][1]["props"]["headline"] = "Order kijiye पहला क्लिक"
    assert any("English letters" in e for e in errors_of(p))
    plan, rep = planner.validate(p, CFG, lenient=True)
    assert rep.errors == []
    text = plan["scenes"][1]["props"]["headline"]
    assert not planner.DEVANAGARI_RE.search(text) and text.startswith("Order")
    assert any("headline" in w for w in rep.warnings)


def test_roman_hinglish_is_readable():
    assert planner.roman_hinglish("पहला क्लिक") == "pahla klik"
    assert planner.roman_hinglish("Har काम") == "Har kaam"


def test_wrong_script_items_found_and_converted():
    p = good()
    p["scenes"][1]["tts"] = "Phone bajta rehta hai"
    p["scenes"][2]["props"]["headline"] = "जवाब आया"

    class Fake:
        def chat(self, messages, json_mode=True, max_tokens=None):
            asked = json.loads(messages[1]["content"])
            answers = {
                k: ("फ़ोन बजता रहता है" if k.startswith("V") else "Jawab aaya")
                for k in asked
            }
            return llm.ChatResult(json.dumps({"items": answers}), "fake", "fake")

    assert len(planner.wrong_script_items(p)) == 2
    assert planner.convert_scripts(Fake(), p) == 2
    assert (
        p["scenes"][1]["tts"] == "फ़ोन बजता रहता है"
        and p["scenes"][2]["props"]["headline"] == "Jawab aaya"
    )


def test_stat_number_must_come_from_script_or_be_sample():
    p = good()
    stat = p["scenes"][3]["props"]
    stat["value"], stat["suffix"], stat["caption"] = 100, "%", "Clinics protected"
    claims = lambda s: [
        e for e in planner.validate(p, CFG, script=s)[1].errors if "invented claim" in e
    ]  # noqa: E731
    assert claims("No numbers here")
    assert claims("Hum 100% data backup dete hain") == []
    plan, rep = planner.validate(p, CFG, script="", lenient=True)
    assert plan["scenes"][3]["props"]["caption"] == "Sample data"


class _FakeHTTPError(llm.urllib.error.HTTPError):
    def __init__(self, code, body, headers):
        import email.message

        msg = email.message.Message()
        for k, v in headers.items():
            msg[k] = v
        super().__init__(llm.GROQ_URL, code, "err", msg, None)
        self._body = body.encode()

    def read(self, *a):
        return self._body


class _FakeResponse:
    def __init__(self):
        import email.message

        self.headers = email.message.Message()
        self.headers["x-ratelimit-remaining-tokens"] = "9000"
        self.headers["x-ratelimit-reset-tokens"] = "6s"

    def read(self):
        return json.dumps(
            {
                "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
                "usage": {"total_tokens": 100},
            }
        ).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _groq(tmp_path, monkeypatch, errors):
    calls, sleeps = [], []

    def fake_urlopen(req, timeout=None):
        calls.append(1)
        if errors:
            raise errors.pop(0)
        return _FakeResponse()

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(llm.time, "sleep", lambda s: sleeps.append(s))
    client = llm.GroqClient({}, llm.UsageLedger(tmp_path / "u.json"))
    client.key = "test"
    return client, calls, sleeps


def test_groq_waits_out_per_minute_limit(tmp_path, monkeypatch):
    """The bug from facebook_1111097811524462: a 60 s per-minute wait made the run switch to the 4B model."""
    err = _FakeHTTPError(
        429, "Rate limit reached ... tokens per minute (TPM)", {"retry-after": "60"}
    )
    client, calls, sleeps = _groq(tmp_path, monkeypatch, [err])
    res = client.chat([{"role": "user", "content": "x"}])
    assert res.text == "{}" and len(calls) == 2 and sleeps and sleeps[0] >= 60
    assert client.disabled_reason == ""


def test_groq_daily_limit_switches_backend(tmp_path, monkeypatch):
    err = _FakeHTTPError(
        429, "Rate limit reached ... tokens per day (TPD)", {"retry-after": "30"}
    )
    client, calls, sleeps = _groq(tmp_path, monkeypatch, [err])
    try:
        client.chat([{"role": "user", "content": "x"}])
        assert False, "should raise"
    except llm.RateLimited:
        pass
    assert "daily" in client.disabled_reason and not sleeps


def test_groq_per_minute_limit_never_switches_groq_off(tmp_path, monkeypatch):
    """facebook_1611488440734699: a per-minute 429 on the small script-conversion request disabled Groq for
    the rest of the run, so every later repair went to the 4B local model."""
    errs = [_FakeHTTPError(429, "Rate limit reached ... tokens per minute (TPM)", {"retry-after": "60"})
            for _ in range(5)]
    client, calls, sleeps = _groq(tmp_path, monkeypatch, errs)
    try:
        client.chat([{"role": "user", "content": "x"}])
        assert False, "should raise"
    except llm.RateLimited:
        pass
    assert client.disabled_reason == "" and client.available()[0]


def test_groq_uses_try_again_time_from_the_message(tmp_path, monkeypatch):
    err = _FakeHTTPError(429, "on tokens per minute (TPM): Limit 8000, Used 7000, Requested 2000. "
                              "Please try again in 7.5s. Need more tokens?", {"retry-after": "60"})
    client, calls, sleeps = _groq(tmp_path, monkeypatch, [err])
    client.chat([{"role": "user", "content": "x"}])
    assert sleeps == [8.5]


def test_groq_request_bigger_than_minute_limit_fails_fast(tmp_path, monkeypatch):
    err = _FakeHTTPError(429, "on tokens per minute (TPM): Limit 6000, Used 0, Requested 9500. "
                              "Please try again in 35s.", {"retry-after": "35"})
    client, calls, sleeps = _groq(tmp_path, monkeypatch, [err])
    try:
        client.chat([{"role": "user", "content": "x"}])
        assert False, "should raise"
    except llm.RateLimited as e:
        assert "max_tokens" in str(e)
    assert not sleeps and client.disabled_reason == ""


def test_groq_paces_itself_with_minute_headers(tmp_path, monkeypatch):
    client, calls, sleeps = _groq(tmp_path, monkeypatch, [])
    client.chat([{"role": "user", "content": "x"}])
    client._minute_left = 100  # pretend the window is nearly used up
    client.chat([{"role": "user", "content": "y" * 3000}])
    assert sleeps and 0 < sleeps[0] <= 90


def test_parse_reset():
    assert llm.parse_reset("7.66s") == 7.66
    assert llm.parse_reset("2m59.56s") == 179.56
    assert llm.parse_reset("250ms") == 0.25
    assert llm.parse_reset("60") == 60.0


class _FakeServer:
    llm = {"model": "local.gguf", "max_tokens": 100, "temperature": 0.7}

    def __init__(self):
        self.calls = 0

    def chat(self, prompt):
        self.calls += 1
        return {
            "choices": [
                {"message": {"content": "LOCAL SCRIPT"}, "finish_reason": "stop"}
            ],
            "usage": {},
        }


class _FakeCloud:
    backend = "groq"
    cfg = {"temperature": 0.5, "max_tokens": 4000}

    def __init__(self, fail=False):
        self.fail, self.calls = fail, 0

    def available(self, messages=None):
        return True, ""

    def chat(self, messages, json_mode=True, max_tokens=None):
        self.calls += 1
        if self.fail:
            raise llm.LLMError("boom")
        return llm.ChatResult(
            "GROQ SCRIPT", "qwen/qwen3.8-27b", "groq", {"completion_tokens": 9}, "stop"
        )


def _script_job(tmp_path):
    (tmp_path / "brief.txt").write_text("AI chatbot for gyms", encoding="utf-8")
    prompt = planner.scriptgen.load_prompt(planner.PROMPTS_DIR, "ad_script", "v6")
    variables = {
        "HANDLE": "@pehlaclick",
        "CTA_KEYWORD": "DHINDORA",
        "FACTS_RULE": "keep facts",
    }
    return prompt, variables


def test_script_written_by_groq_first(tmp_path):
    prompt, variables = _script_job(tmp_path)
    server, cloud = _FakeServer(), _FakeCloud()
    assert (
        planner.scriptgen.generate_script(
            tmp_path, prompt, server, "brief.txt", False, variables, cloud=cloud
        )
        == "done"
    )
    meta = json.loads((tmp_path / "ad_script_v6.json").read_text(encoding="utf-8"))
    assert (tmp_path / "ad_script_v6.txt").read_text(
        encoding="utf-8"
    ).strip() == "GROQ SCRIPT"
    assert (
        meta["backend"] == "groq"
        and meta["requested_backend"] == "groq"
        and server.calls == 0
    )


def test_script_falls_back_to_local_when_groq_fails(tmp_path):
    prompt, variables = _script_job(tmp_path)
    server = _FakeServer()
    planner.scriptgen.generate_script(
        tmp_path,
        prompt,
        server,
        "brief.txt",
        False,
        variables,
        cloud=_FakeCloud(fail=True),
    )
    meta = json.loads((tmp_path / "ad_script_v6.json").read_text(encoding="utf-8"))
    assert (
        meta["backend"] == "local"
        and meta["requested_backend"] == "groq"
        and server.calls == 1
    )
    # a fallback-made script is not regenerated on the next run (requested backend is unchanged)
    assert (
        planner.scriptgen.generate_script(
            tmp_path, prompt, server, "brief.txt", False, variables, cloud=_FakeCloud()
        )
        == "skipped"
    )


def test_switching_to_groq_regenerates_a_local_script(tmp_path):
    prompt, variables = _script_job(tmp_path)
    planner.scriptgen.generate_script(
        tmp_path, prompt, _FakeServer(), "brief.txt", False, variables
    )  # local only
    cloud = _FakeCloud()
    assert (
        planner.scriptgen.generate_script(
            tmp_path, prompt, _FakeServer(), "brief.txt", False, variables, cloud=cloud
        )
        == "done"
    )
    assert cloud.calls == 1


def test_invented_offer_rejected():
    p = good()
    p["scenes"][-1]["props"]["line"] = "DM karo for *free demo*"
    errs = planner.validate(p, CFG, script=RESTAURANT_SCRIPT)[1].errors
    assert any("demo" in e for e in errs) and any("free" in e for e in errs)
    assert not [
        e
        for e in planner.validate(
            p, CFG, script=RESTAURANT_SCRIPT + " free demo milega"
        )[1].errors
        if "offer" in e
    ]


def test_roman_hindi_in_tts_rejected_and_sent_to_conversion():
    p = good()
    p["scenes"][1]["tts"] = "आपका business ताकि आप upar काम कर सकें, har din."
    assert any("English letters" in e and "upar" in e for e in errors_of(p))
    assert ["scenes", 1, "tts"] in [path for path, _ in planner.wrong_script_items(p).values()]
    plan, rep = planner.validate(p, CFG, lenient=True)
    assert not any("upar" in e for e in rep.errors) and any("upar" in f for f in rep.fixes)
    assert "ऊपर" in plan["scenes"][1]["tts"] and any("auto-converted" in w for w in rep.warnings)


def test_stray_roman_hindi_word_fixed_in_code():
    """facebook_1611488440734699: one "aur" left in a Devanagari line cost 3 repair rounds, switched to
    the 4B model and still reached the voice."""
    p = good()
    p["scenes"][0]["tts"] = ("तीन सौ guards, पचास sites, दिन रात दो shifts। क्या आपका पूरा हिसाब सिर्फ "
                             "WhatsApp aur register पे है?")
    plan, rep = planner.validate(p, CFG)
    assert not any("English letters" in e for e in rep.errors)
    assert "WhatsApp और register" in plan["scenes"][0]["tts"]


def test_mostly_roman_line_still_goes_to_the_model():
    p = good()
    p["scenes"][0]["tts"] = ("तीन सौ guards, पचास sites, din raat do shifts. Kya aapka pura hisaab sirf "
                             "WhatsApp aur register pe hai?")
    plan, rep = planner.validate(p, CFG)
    assert any("English letters" in e for e in rep.errors)   # "pura", "pe" aren't in the word list
    assert "aur" in plan["scenes"][0]["tts"]


def test_conversion_accepts_a_word_the_model_left_in_english_letters():
    p = good()
    p["scenes"][1]["tts"] = "Phone bajta rehta hai aur koi uthata nahi"

    class Fake:
        def chat(self, messages, json_mode=True, max_tokens=None):
            assert max_tokens and max_tokens < 4000   # small side request
            return llm.ChatResult(json.dumps({"items": {"V0": "फ़ोन बजता रहता है aur कोई उठाता नहीं"}}), "f", "f")

    assert planner.convert_scripts(Fake(), p) == 1
    assert p["scenes"][1]["tts"] == "फ़ोन बजता रहता है और कोई उठाता नहीं"


def test_broken_structure_scores_worse_than_small_fixes():
    small = ["scenes[7].props.steps[2].title: 23 characters, max 18", "scenes[8].tts: the CTA line must say DM"]
    broken = ["scenes: needs 7-12 scenes, got 2", "voice lines total 31 words; aim for 150-230"]
    assert planner.plan_badness(broken) > planner.plan_badness(small)


def test_repair_starts_from_the_closest_plan(tmp_path):
    """A fallback model's 2-scene answer must not become the plan the next round repairs."""
    near = good()
    near["scenes"][0]["props"]["line1"] = "Yeh ek bahut lamba headline hai jo screen par fit nahi hoga kabhi bhi"
    worse = good()
    worse["scenes"] = worse["scenes"][:1] + worse["scenes"][-1:]
    answers, asked = [near, worse, good()], []

    class Fake:
        backend, model = "fake", "fake"

        def available(self, messages=None):
            return True, ""

        def chat(self, messages, json_mode=True, max_tokens=None):
            asked.append(messages[-1]["content"])
            return llm.ChatResult(json.dumps(answers.pop(0), ensure_ascii=False), "fake", "fake")

    assert planner.make_plan(tmp_path, CFG, "", "", [Fake()], force=True) == "done"
    third = asked[2]
    assert "lamba headline" in third and json.dumps(near["scenes"][3], ensure_ascii=False)[:40] in third


def test_brand_gives_slogan_in_devanagari_for_tts():
    brand = planner.PlanPrompt(CFG).variables("Topic: x", "")["BRAND"]
    assert planner.SLOGAN_TTS in brand
