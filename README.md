# Link-to-Transcript Pipeline

Paste a video link (Instagram reel, Facebook reel, YouTube) and get a **Hinglish transcript** and subtitles back. You don't type any commands or file names.

The pipeline downloads the video, pulls out the audio, and transcribes it with Whisper. If the transcript comes out in Devanagari, it also makes a copy in Roman script, so the text reads as Hinglish ("aaj hum ek nayi video bana rahe hain") rather than Hindi script.

It can also go all the way: paste a link **or type a topic**, and it makes a finished **PehlaClick promo reel** (1080×1920) in your brand and your cloned voice. See [Make a video automatically](#make-a-video-automatically-link-or-topic).

> Only process videos you made or have the rights to.

---

## Make a video automatically (link or topic)

1. One time: run `setup.bat`, then create a file **`.env`** in the project folder (copy `.env.example`) and add your Groq key: `GROQ_API_KEY=...`. Without a key, the local model writes the scene plan instead (slower).
2. Double-click **`run.bat`** and paste a link to a reel you own, **or** type a topic such as `AI chatbot for restaurants`. You can also use **`make_topic_video.bat`**.
3. Wait. The finished video is `output\<job>\video_pehlaclick.mp4`, with the post text in `post_caption.txt`.

What happens, step by step (each step is skipped if its result is already there):

| Step | What it does | Model |
| --- | --- | --- |
| source | link: download + transcribe; topic: saved as `brief.txt` | Whisper medium (local) |
| script | writes a Hinglish ad script (`ad_script_v6.txt`) | Groq `qwen/qwen3.8-27b`, local model as fallback |
| plan | turns the script into scenes, screen text and voice lines (`video_plan.json`), then checks them | Groq `qwen/qwen3.8-27b`, local model as fallback |
| voice | speaks every line in your voice; Whisper listens back and redoes garbled takes | Jugnu + Whisper small (local) |
| render | draws the reel with the PehlaClick templates | Remotion |
| caption | writes `post_caption.txt` | — |

Useful options (add them after `run.bat`, or use `python autopilot.py ...`):

- `--review`: pause after the plan so you can edit `video_plan.json` before the voice is made (or set `video.review: true`).
- `--from voice` (or `script`, `plan`, `render`, `caption`): redo that step and everything after it, for example `run.bat output\topic_ai_chatbot_for_restaurants_20261128-1600 --from render`.
- `--no-render`: stop after the voice.
- Put several links or topics in `links.txt` (one per line) and press Enter without typing anything to make them all.

Groq's free plan allows 1,000 requests and 200,000 tokens a day for this model. One video uses about 8–12k tokens (script + plan), so roughly 15–20 videos a day. The pipeline counts usage in `logs\groq_usage.json` and switches to the local model before the limit is reached (`groq.daily_token_budget` in `config.yaml`).

A voice line still scores low after the retries? The log names it. Listen to it, and if it sounds wrong, run `python voice.py --job output\<job> <scene id>` and then `run.bat output\<job> --from render`.

---

## What it's for

- Turning your own reels and videos into text you can reuse in captions, posts, scripts and blogs
- Making `.srt` subtitle files to upload alongside a video
- Processing a whole list of links in one go

---

## Quick start

### 1. One-time setup

Double-click **`setup.bat`**. It:

1. Finds Python 3.11
2. Creates a private Python environment in `.venv\`
3. Installs the packages (about 3 GB because of PyTorch, so this takes several minutes)
4. Checks that `ffmpeg` is installed
5. Downloads the Whisper model into `models\`

When it finishes it prints `=== Setup complete ===`.

### 2. Transcribe one video

1. Double-click **`transcribe.bat`** (`run.bat` now makes the full video; see above).
2. Paste the link and press **Enter**.
3. When it finishes, open the `output\` folder.

### 3. Transcribe many videos

1. Open **`links.txt`** and put one link on each line. Lines starting with `#` are ignored.
2. Double-click **`transcribe.bat`** and press **Enter** without typing a link.

Videos that already have a transcript are **skipped**, so you can run the same list again safely.

---

## Output

Each video gets its own folder, named after the platform and the video's ID:

```text
output\
└── instagram_DAbC123xyz\
    ├── video.mp4               the downloaded video (kept by default)
    ├── transcript.txt          full transcript
    ├── subtitles.srt           timed subtitles
    ├── transcript_roman.txt    Roman copy (only if Devanagari appeared)
    ├── subtitles_roman.srt     Roman subtitles (only if Devanagari appeared)
    ├── metadata.json           title, uploader, duration, URL, dates
    ├── ad_script_v1.txt        ad script written by the local LLM from the transcript
    └── ad_script_v1.json       which prompt version/hash, model, tokens and time made it
```

---

## Ad script stage (local LLM)

After transcription, the pipeline turns each `transcript.txt` into a full ad script
(concept, voiceover, scene breakdown, music, CTAs, captions) using a local
llama.cpp model and the prompt in `prompts/ad_script/`.

- Whisper is unloaded first, then `llama-server` is started (GPU), used for every
  video in the run, and shut down at the end. Its log is `logs\llama-server.log`.
- If a `llama-server` is already running on the configured port, it is reused and left running.
- Videos skipped by transcription still get a script if they don't have one yet.

### Prompt versioning

```text
prompts\ad_script├── v1.txt          the prompt; {{TRANSCRIPT}} marks where the transcript goes
├── v2.txt          (next version, when you make one)
└── CHANGELOG.md    what changed in each version and why
```

To change the prompt: copy the newest file to the next number, edit the copy, add a
line to `CHANGELOG.md`, and run `run_scripts.bat`. The newest version is used
automatically and writes its own `ad_script_v2.txt` next to `v1`, so you can compare.
Don't edit a version that has already been used; if you do, the pipeline sees the
changed hash, warns, and regenerates.

| Command | What it does |
|---|---|
| `run_scripts.bat` | Make scripts for every transcript in `output\` that lacks one for the active prompt version |
| `pipeline.py --scripts-only --prompt-version v1` | Use a specific version |
| `pipeline.py --scripts-only --force-script` | Regenerate even if the file exists |
| `pipeline.py --no-script <link>` | Transcribe only |
| `pipeline.py --list-prompts` | Show versions and which one is active |

A log of every run is saved in `logs\pipeline.log`. At the end of each run you'll see a summary like `2 done, 1 skipped, 0 failed`. A failed link doesn't stop the others.

---

## Settings (`config.yaml`)

Open `config.yaml` in any text editor. You don't need to change any code.

| Setting | What it does | Default |
|---|---|---|
| `whisper_model` | `tiny`, `base`, `small`, `medium` or `large`. Bigger models are more accurate but slower and use more space. | `medium` |
| `whisper_device` | `auto` (GPU if PyTorch sees one), `cuda` or `cpu` | `auto` |
| `language` | `hi` (Hindi/Hinglish), `en` or `auto` | `hi` |
| `hinglish_prompt` | A sample sentence that nudges Whisper to write Roman Hinglish | Hinglish sentence |
| `outputs` | Which files to create: `txt`, `roman`, `srt`, `metadata` | all |
| `keep_video` | Keep `video.mp4` after transcribing | `true` |
| `keep_audio` | Keep the extracted `audio.wav` | `false` |
| `cookies_from_browser` | `none`, `chrome`, `edge` or `firefox`. Use your browser's login when Instagram blocks the download. | `none` |
| `update_ytdlp_on_run` | Update the downloader before each run. Keep this on, because Instagram and Facebook changes break old versions. | `true` |
| `output_dir` | Where results go (a folder inside the project or a full path) | `output` |
| `models_dir` | Where Whisper models are stored | `models` |
| `script.*` | Ad script stage: `enabled`, `prompt`, `prompt_version` (`latest` or `v1`...), `source` | on, `ad_script`, `latest` |
| `llm.*` | llama.cpp: `server_exe`, `model` (.gguf), `port`, `gpu_layers`, `context`, `max_tokens`, `temperature` | `D:\llama.cpp`, port 8090 |

If you change `whisper_model`, the new model downloads into `models\` automatically on the next run.

---

## Command-line use (optional)

From the project folder:

```bat
.venv\Scripts\python pipeline.py <link1> <link2>            :: transcribe these links
.venv\Scripts\python pipeline.py --links-file mylist.txt    :: use a different list
.venv\Scripts\python pipeline.py --model medium <link>      :: one-off model override
.venv\Scripts\python pipeline.py --language auto <link>     :: one-off language override
.venv\Scripts\python pipeline.py --download-model           :: only fetch the configured model
```

---

## Tech stack

| Part | Tool | Role |
|---|---|---|
| Language | **Python 3.11** | All the pipeline logic is in `pipeline.py` |
| Downloader | **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** | Downloads videos from Instagram, Facebook, YouTube and more |
| Media processing | **[FFmpeg](https://ffmpeg.org/)** | Merges video and audio, and converts audio to 16 kHz mono WAV |
| Speech-to-text | **[OpenAI Whisper](https://github.com/openai/whisper)** (`openai-whisper`) | Runs on your machine. No API key and no uploads |
| ML runtime | **PyTorch** (CUDA build if an NVIDIA GPU is found, else CPU) | Runs the Whisper model |
| LLM | **[llama.cpp](https://github.com/ggml-org/llama.cpp)** `llama-server` | Writes the ad script from the transcript |
| Transliteration | **[indic-transliteration](https://github.com/indic-transliteration/indic_transliteration_py)** | Converts Devanagari to Roman (ITRANS scheme) |
| Config | **PyYAML** | Reads `config.yaml` |
| Launchers | **Windows batch files** | `setup.bat` and `run.bat` for double-click use |

Transcription runs entirely on your own computer. The only network traffic is downloading the videos, the packages and the model.

**GPU use (4 GB card).** Whisper `medium` runs on CUDA with fp16 weights (about 1.7 GB peak).
It runs in its own worker process, and when transcription ends that process exits, so the GPU is
completely free (including PyTorch's CUDA context) before `llama-server` starts. Only one model
is on the GPU at a time. The LLM uses a q8_0 KV cache and flash attention so a 16k context fits.

**The model only runs when it's needed.** Nothing keeps running in the background. The Whisper model starts only when a video actually needs transcribing, so it never starts if every link is skipped or fails. It's reused for the rest of the run, then shut down to free its memory as soon as the last video is finished, even after an error or Ctrl+C. The log shows `Whisper model started.` and `Whisper model shut down (memory released).`

### How it works

```text
link ─► yt-dlp probe (platform + ID) ─► skip if already done
     ─► yt-dlp download ─► video.mp4 + metadata.json
     ─► ffmpeg ─► audio.wav (16 kHz mono)
     ─► Whisper (language=hi + Hinglish prompt) ─► transcript.txt + subtitles.srt
     ─► Devanagari found? ─► transcript_roman.txt + subtitles_roman.srt
     ─► clean up video/audio according to config
     ─► (Whisper unloaded) llama-server + prompts/ad_script/vN.txt ─► ad_script_vN.txt
```

---

## Project layout

```text
company_marketting\
├── setup.bat          one-time setup
├── run.bat            everyday entry point
├── pipeline.py        pipeline logic (download, transcribe, orchestration)
├── scriptgen.py       ad script stage: prompt versions + llama-server lifecycle
├── prompts\           versioned LLM prompts (prompts\ad_script\v1.txt ...)
├── run_scripts.bat    generate ad scripts for existing transcripts
├── config.yaml        your settings
├── requirements.txt   Python packages
├── links.txt          batch list of links
├── docs\              HANDOFF.md and PLAN.md (design notes)
├── .venv\             Python environment (created by setup.bat)
├── models\            Whisper models (e.g. small.pt, 461 MB)
├── output\            results, one folder per video
└── logs\              pipeline.log
```

Every path comes from the project's own location, so you can move or rename the folder.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `The virtual environment is missing` | Run `setup.bat` first. |
| `ffmpeg not found on PATH` | Run `winget install Gyan.FFmpeg`, then open a new window. |
| Instagram says login required or the video is unavailable | Set `cookies_from_browser: chrome` (or `edge`/`firefox`) in `config.yaml`, and stay logged in to Instagram in that browser. |
| A download fails that used to work | Make sure `update_ytdlp_on_run: true`. Platforms change often. |
| The transcript is in Hindi script | Use `transcript_roman.txt`. ITRANS spelling is readable but not perfect (`namaste dostoM`). |
| Transcription is slow | Check the log says `Starting Whisper 'medium' on CUDA`. If it says CPU, re-run `setup.bat` to get the CUDA build of PyTorch. |
| `Output hit the token limit` | Raise `llm.max_tokens` and `llm.context` in `config.yaml`. |
| You need to re-transcribe a video | Delete its folder in `output\` (or just `transcript.txt`), then run again. |

---

## Make the promo video (Remotion)

`video/` holds a coded motion-graphics reel (1080×1920, dark/orange style): hook, 3 problems, "Ek System", 6 solution scenes, CTA.

1. Edit the voice lines in **`video/voiceover.json`** (Hindi words in Devanagari, English words in English reads best).
2. Double-click **`make_video.bat`**. It makes the voiceover, fits each scene to its line, and renders `video\out\clinic_ep02.mp4`.

Voice settings are in the `voice:` section of `config.yaml`:

| provider | Notes |
|---|---|
| `jugnu` (default) | Local open model, Jugnu Pocket TTS (Hindi/English/Hinglish), clones the voice in `voices/my_voice.wav` (5–15 s clean speech, a voice you have consent to use). One-time: accept the terms at huggingface.co/altslate/jugnu-pocket-tts and huggingface.co/kyutai/pocket-tts while logged in. Credit "Jugnu Pocket TTS, altslate labs" (CC BY 4.0). |
| `edge` | Free Microsoft Hindi voices (`hi-IN-MadhurNeural`, `hi-IN-SwaraNeural`). Needs internet. Good for drafts; check Microsoft's terms before paid ad use. |
| `elevenlabs` | Paid, most natural Hinglish. Put `ELEVENLABS_API_KEY=...` in `.env` and set `elevenlabs_voice_id`. |
| `none` | No voice; uses the `seconds` per scene. Add your own recording in an editor. |

To tweak visuals live: `cd video` then `npm run studio` (opens a preview in the browser). Scene code is in `video/src/scenes/`.

### PehlaClick brand video

`make_pehla_video.bat` makes the PehlaClick intro reel (`video\out\pehlaclick_intro.mp4`) in the brand kit style from `my_brand/` (teal + lime, Poppins + Mukta, drum logo, `@pehlaclick`). Edit the lines in `video/voiceover_pehla.json`; scenes are in `video/src/pehla/`. Write the brand name as "पहला क्लिक" in voice lines, which Jugnu pronounces more clearly.

### Clinic video in PehlaClick branding

`make_clinic_pehla_video.bat` renders the same clinic reel in PehlaClick style (`video\out\clinic_pehlaclick.mp4`), with lines from `video/voiceover_clinic_pehla.json`. Both clinic versions share the scenes in `video/src/scenes/`; colours, fonts, logo, handle and caps come from the theme in `video/src/theme.ts`.
If one voice line comes out garbled, regenerate just that scene: `.venv\Scripts\python.exe voice.py clinic_pehla system` (scene ids from the JSON), then render again.
