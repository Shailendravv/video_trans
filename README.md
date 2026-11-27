# Link-to-Transcript Pipeline

Paste a video link (Instagram reel, Facebook reel, YouTube) and get a **Hinglish transcript** and subtitles back. You don't type any commands or file names.

The pipeline downloads the video, pulls out the audio, and transcribes it with Whisper. If the transcript comes out in Devanagari, it also makes a copy in Roman script, so the text reads as Hinglish ("aaj hum ek nayi video bana rahe hain") rather than Hindi script.

> Only process videos you made or have the rights to.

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

1. Double-click **`run.bat`**.
2. Paste the link and press **Enter**.
3. When it finishes, open the `output\` folder.

### 3. Transcribe many videos

1. Open **`links.txt`** and put one link on each line. Lines starting with `#` are ignored.
2. Double-click **`run.bat`** and press **Enter** without typing a link.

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
    └── metadata.json           title, uploader, duration, URL, dates
```

A log of every run is saved in `logs\pipeline.log`. At the end of each run you'll see a summary like `2 done, 1 skipped, 0 failed`. A failed link doesn't stop the others.

---

## Settings (`config.yaml`)

Open `config.yaml` in any text editor. You don't need to change any code.

| Setting | What it does | Default |
|---|---|---|
| `whisper_model` | `tiny`, `base`, `small`, `medium` or `large`. Bigger models are more accurate but slower and use more space. | `small` |
| `language` | `hi` (Hindi/Hinglish), `en` or `auto` | `hi` |
| `hinglish_prompt` | A sample sentence that nudges Whisper to write Roman Hinglish | Hinglish sentence |
| `outputs` | Which files to create: `txt`, `roman`, `srt`, `metadata` | all |
| `keep_video` | Keep `video.mp4` after transcribing | `true` |
| `keep_audio` | Keep the extracted `audio.wav` | `false` |
| `cookies_from_browser` | `none`, `chrome`, `edge` or `firefox`. Use your browser's login when Instagram blocks the download. | `none` |
| `update_ytdlp_on_run` | Update the downloader before each run. Keep this on, because Instagram and Facebook changes break old versions. | `true` |
| `output_dir` | Where results go (a folder inside the project or a full path) | `output` |
| `models_dir` | Where Whisper models are stored | `models` |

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
| ML runtime | **PyTorch** (CPU) | Runs the Whisper model |
| Transliteration | **[indic-transliteration](https://github.com/indic-transliteration/indic_transliteration_py)** | Converts Devanagari to Roman (ITRANS scheme) |
| Config | **PyYAML** | Reads `config.yaml` |
| Launchers | **Windows batch files** | `setup.bat` and `run.bat` for double-click use |

Transcription runs entirely on your own computer. The only network traffic is downloading the videos, the packages and the model.

**The model only runs when it's needed.** Nothing keeps running in the background. The Whisper model starts only when a video actually needs transcribing, so it never starts if every link is skipped or fails. It's reused for the rest of the run, then shut down to free its memory as soon as the last video is finished, even after an error or Ctrl+C. The log shows `Whisper model started.` and `Whisper model shut down (memory released).`

### How it works

```text
link ─► yt-dlp probe (platform + ID) ─► skip if already done
     ─► yt-dlp download ─► video.mp4 + metadata.json
     ─► ffmpeg ─► audio.wav (16 kHz mono)
     ─► Whisper (language=hi + Hinglish prompt) ─► transcript.txt + subtitles.srt
     ─► Devanagari found? ─► transcript_roman.txt + subtitles_roman.srt
     ─► clean up video/audio according to config
```

---

## Project layout

```text
company_marketting\
├── setup.bat          one-time setup
├── run.bat            everyday entry point
├── pipeline.py        all pipeline logic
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
| Transcription is slow | It runs on the CPU. Try `whisper_model: base` or `tiny` for speed, or `medium` for accuracy. |
| You need to re-transcribe a video | Delete its folder in `output\` (or just `transcript.txt`), then run again. |
