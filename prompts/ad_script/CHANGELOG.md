# ad_script prompt versions

Rules:

- Never edit a version file after it has produced output. Copy the newest file
  to the next number (v1.txt -> v2.txt), edit the copy, and add an entry below.

- Every prompt must contain `{{TRANSCRIPT}}` where the transcript goes.

- The pipeline uses the highest version unless `script.prompt_version` in
  config.yaml (or `--prompt-version`) pins one. Each version writes its own
  `ad_script_vN.txt`, so versions can be compared side by side.

- Each output's `ad_script_vN.json` stores the prompt's SHA-256. If a version
  file is edited anyway, the pipeline notices and regenerates with a warning.

## v6 — 2026-11-28

Fixes from the machine-rental reel (facebook_1111097811524462). v5's hook example was about a
restaurant, and a small model copied it into a machine-rental video. Now: no topic examples at all;
cover every problem and every step of the raw content in order, instead of 2-3 problems and 2-4 features;
the hook uses the reel's strongest fact; misheard technical words are corrected ("ऑटो पी" = OTP,
"डशबोड" = dashboard, "आर मेतर" = hour meter); the facts rule comes from config (`{{FACTS_RULE}}`:
`video.reuse_source_facts` true = the user's own reel, keep its real numbers).

## v5 — 2026-11-28

Topic-agnostic, for dynamic videos (autopilot.py). The raw content can be a reel transcript or
just a typed topic. The ad always promotes PehlaClick (software company: Mobile App, Web & SaaS,
AI Automation) building the solution for the viewer; handle and CTA keyword come from config
(`{{HANDLE}}`, `{{CTA_KEYWORD}}`). Never reuses brand or person names from the source ("similar,
not the same"). Output trimmed to what the scene planner needs (voiceover per scene, on-screen
ideas, caption, missing info) to save tokens. v4 stays for the clinic reel (`--prompt-version v4`).

## v4 — 2026-11-28

Make every line make sense. v1's hook ("aaj ka khazana, kal ki paarchi par
nasha hai") was poetic nonsense; v3 copied garbled transcript lines ("phone
bahar jaata hai", "9 ghante aate hain", "kite kamae hui").

- Hook: must be plain and direct, with a good and a bad example.
- New "CLARITY RULES": literal meaning only, no metaphors or wordplay,
  understand each noisy transcript sentence before rewriting it, standard
  Roman Hindi spelling, numbers keep their meaning (9 baje stays a time).
- Final self-check: "Would a doctor understand this immediately?"

## v3 — 2026-11-28

Add the product brand name. v2 output took "Klinnik" (a Whisper mishearing of
"clinic") as the product name.

- Product brand name: Pehla Click. Engineer Code Wala is now labelled as the
  company / social handle that makes it.
- Solution section introduces the app by name.
- New fact rule 5: never take brand names from the transcript; it is
  speech-to-text, so fix misspellings silently instead of copying them.

## v2 — 2026-11-28

Ban invented numbers and offers. v1 output added "1000+ Doctors" and a "free demo"
that were not in the transcript.

- New "STRICT FACT RULES" section: numbers only if they appear in the transcript
  (scene numbers/durations allowed); no offers, pricing, trials, demos, social
  proof or CTAs that aren't in the transcript.

- Removed v1's own demo invitations (objective 7, CTA row in the structure table).

- CTA variations must reuse the transcript's call to action.

- New deliverable 9 "Missing Information": the model lists facts the client
  should supply instead of making them up.

- Final self-check against the transcript before finishing.

## v1 — 2026-11-27

Initial prompt: Clinic Management App ad for Engineer Code Wala, Hinglish,
8 deliverables (concept, VO script, scene breakdown, visuals, music, editing,
3 CTAs, social optimization).
