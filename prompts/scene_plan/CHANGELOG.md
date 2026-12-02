# scene_plan prompt versions

Turns an ad script into `video_plan.json` for the `PehlaDynamic` Remotion composition (see `planner.py`).

Rules:

- Never edit a version file after it has produced output. Copy the newest file to the next number, edit the copy, and add an entry below.
- The file has two parts split by a line `=== USER ===`: the system part (rules, templates, brand) and the user part (the script).
- Placeholders: `{{TEMPLATES}}` (generated from `planner.TEMPLATES`, so limits never drift from the validator), `{{BRAND}}`, `{{KEYWORD}}`, `{{SCENES_MIN}}`, `{{SCENES_MAX}}`, `{{SCRIPT}}`, `{{AVOID}}` (old brand names, plus the source's numbers when `video.reuse_source_facts` is false), `{{FACTS}}`, `{{TOPIC}}` (the script's own topic line).
- Repair rounds reuse only the system part plus the errors and the previous JSON, to save Groq tokens.
- Never put a topic-specific example in a prompt (see v2): small models copy example sentences into unrelated videos.

## v3 — 2026-12-02

Voice lines in facebook_1120975534091295 were misread. The CTA copied the slogan and a script line in Roman Hinglish ("Har mahine ek kaam apne haath se nikal dein. Business ka dhindora, online!"), and the voice said "हार महाइन एक कैम अपने हैत सी". Another line cut "business ke upar kaam, andar nahi" down to "upar काम". New rules: no Hindi words in English letters in tts, and keep both halves of a contrast. `{{BRAND}}` now gives the slogan's tts form (`video.slogan_tts`), and the validator flags Roman Hindi words (`voice.roman_hindi_words`).

## v2 — 2026-11-28

Fixes the restaurant hook that appeared in the machine-rental video: v1's voice-line example was a restaurant sentence, and the local 4B model copied it word for word during a repair. Now: examples are topic-neutral and marked as format only; the topic line is stated at the top and repeated in every repair request; every problem and feature of the script must be covered (group small points instead of dropping them); the hook uses the script's strongest fact; real facts and numbers are kept for the user's own reels (`{{FACTS}}`). The validator also rejects scenes that share no words with the script (`planner.off_topic_scenes`).

## v1 — 2026-11-28

First version. Ten templates, story arc hook → problems → solution → features → steps → cta, Roman Hinglish on screen, Devanagari + English voice lines with no digits, brand spoken as "पहला क्लिक", new sample data only, no invented claims.
