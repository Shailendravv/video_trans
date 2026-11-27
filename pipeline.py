"""Link-to-Transcript Pipeline.

Paste a video link (or fill links.txt) -> download, extract audio, transcribe to
Hinglish with Whisper, transliterate Devanagari to Roman, write SRT + metadata.

Every path derives from this file's location, so the folder can move anywhere.
Only process videos you made or have rights to.
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "config.yaml"
LOG_PATH = BASE / "logs" / "pipeline.log"

DEFAULTS = {
    "whisper_model": "small",
    "language": "hi",
    "hinglish_prompt": "Yeh baat Hinglish mein ho rahi hai, Hindi aur English words mix hain.",
    "outputs": ["txt", "roman", "srt", "metadata"],
    "keep_video": True,
    "keep_audio": False,
    "cookies_from_browser": "none",
    "update_ytdlp_on_run": True,
    "output_dir": "output",
    "models_dir": "models",
}

log = logging.getLogger("pipeline")


# --------------------------------------------------------------------------- setup
def setup_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%Y-%m-%d %H:%M:%S")
    fh = logging.FileHandler(LOG_PATH, encoding="utf-8")
    fh.setFormatter(fmt)
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter("%(message)s"))
    log.setLevel(logging.INFO)
    log.addHandler(fh)
    log.addHandler(ch)


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    if CONFIG_PATH.is_file():
        with CONFIG_PATH.open(encoding="utf-8") as f:
            cfg.update(yaml.safe_load(f) or {})
    return cfg


def resolve_dir(value: str) -> Path:
    p = Path(str(value)).expanduser()
    return p if p.is_absolute() else BASE / p


# --------------------------------------------------------------------------- input
def read_links_file(path: Path) -> list[str]:
    if not path.is_file():
        return []
    links = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            links.append(line)
    return links


def collect_links(args: argparse.Namespace) -> list[str]:
    if args.urls:
        return args.urls
    links_file = Path(args.links_file) if args.links_file else BASE / "links.txt"
    if not links_file.is_absolute():
        links_file = BASE / links_file
    if args.links_file:
        return read_links_file(links_file)
    try:
        typed = input("Paste a video link (or press Enter to use links.txt): ").strip()
    except EOFError:
        typed = ""
    if typed:
        return [typed]
    links = read_links_file(links_file)
    if not links:
        log.info("No link entered and %s has no links.", links_file.name)
    return links


# --------------------------------------------------------------------------- helpers
def has_devanagari(text: str) -> bool:
    return any("ऀ" <= ch <= "ॿ" for ch in text)


def to_roman(text: str) -> str:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate

    return transliterate(text, sanscript.DEVANAGARI, sanscript.ITRANS)


def safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", s).strip("_") or "unknown"


def srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(segments: list[dict], path: Path, roman: bool = False) -> None:
    blocks = []
    for i, seg in enumerate(segments, 1):
        text = seg["text"].strip()
        if roman and has_devanagari(text):
            text = to_roman(text)
        blocks.append(f"{i}\n{srt_time(seg['start'])} --> {srt_time(seg['end'])}\n{text}\n")
    path.write_text("\n".join(blocks), encoding="utf-8")


def ydl_base_opts(cfg: dict) -> dict:
    opts = {"quiet": True, "no_warnings": True, "noplaylist": True}
    browser = str(cfg.get("cookies_from_browser") or "none").lower()
    if browser != "none":
        opts["cookiesfrombrowser"] = (browser,)
    return opts


# --------------------------------------------------------------------------- whisper
def ensure_model(name: str, models_dir: Path) -> Path:
    """Make sure <models_dir>/<name>.pt exists. Reuse the default cache copy if present."""
    import whisper

    if name not in whisper._MODELS:
        raise SystemExit(f"Unknown Whisper model '{name}'. Options: {', '.join(whisper.available_models())}")
    models_dir.mkdir(parents=True, exist_ok=True)
    url = whisper._MODELS[name]
    target = models_dir / Path(url).name
    if not target.is_file():
        cached = Path.home() / ".cache" / "whisper" / Path(url).name
        if cached.is_file():
            log.info("Copying %s from %s (skips download)...", target.name, cached.parent)
            shutil.copy2(cached, target)
    # whisper._download verifies the SHA256 and downloads if missing or corrupt.
    whisper._download(url, str(models_dir), in_memory=False)
    return target


class Transcriber:
    """Starts the Whisper model only when a video actually needs transcribing,
    reuses it for the rest of the run, and shuts it down (frees RAM/VRAM) when the
    run ends, even on errors or Ctrl+C. Use it as a context manager."""

    def __init__(self, cfg: dict, models_dir: Path):
        self.cfg = cfg
        self.models_dir = models_dir
        self.model = None

    def __enter__(self) -> "Transcriber":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        if self.model is None:
            return
        import gc

        import torch

        self.model = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        log.info("Whisper model shut down (memory released).")

    def transcribe(self, audio: Path) -> dict:
        import torch
        import whisper

        if self.model is None:
            name = self.cfg["whisper_model"]
            ensure_model(name, self.models_dir)
            log.info("Loading Whisper model '%s' from %s ...", name, self.models_dir)
            self.model = whisper.load_model(name, download_root=str(self.models_dir))
            log.info("Whisper model started.")
        lang = str(self.cfg.get("language") or "auto").lower()
        prompt = self.cfg.get("hinglish_prompt") or None
        return self.model.transcribe(
            str(audio),
            language=None if lang == "auto" else lang,
            initial_prompt=prompt,
            fp16=torch.cuda.is_available(),
        )


# --------------------------------------------------------------------------- pipeline
def process_link(url: str, cfg: dict, out_root: Path, transcriber: Transcriber) -> str:
    """Returns 'done' or 'skipped'. Raises on failure."""
    import yt_dlp

    outputs = set(cfg.get("outputs") or [])

    # 1. Probe
    with yt_dlp.YoutubeDL(ydl_base_opts(cfg)) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("_type") == "playlist" and info.get("entries"):
        info = next(e for e in info["entries"] if e)
    platform = safe_name(str(info.get("extractor_key") or info.get("extractor") or "video")).lower()
    vid = safe_name(str(info.get("id") or "unknown"))
    folder = out_root / f"{platform}_{vid}"
    transcript_path = folder / "transcript.txt"
    if transcript_path.is_file():
        log.info("  Skipped: already transcribed -> %s", folder)
        return "skipped"
    folder.mkdir(parents=True, exist_ok=True)
    log.info("  Folder: %s", folder)

    # 2. Download
    video = next(iter(folder.glob("video.*")), None)
    if video is None:
        log.info("  Downloading...")
        opts = ydl_base_opts(cfg) | {
            "outtmpl": str(folder / "video.%(ext)s"),
            "format": "bv*+ba/b",
            "merge_output_format": "mp4",
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)
        video = next((p for p in folder.glob("video.*") if p.suffix != ".part"), None)
        if video is None:
            raise RuntimeError("Download finished but no video file was found.")
    else:
        log.info("  Reusing existing %s", video.name)

    if "metadata" in outputs:
        meta = {
            "title": info.get("title"),
            "uploader": info.get("uploader"),
            "duration": info.get("duration"),
            "url": info.get("webpage_url") or url,
            "upload_date": info.get("upload_date"),
            "platform": platform,
            "id": info.get("id"),
            "whisper_model": cfg["whisper_model"],
            "language": cfg.get("language"),
            "processed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        (folder / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. Audio
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH. Install it: winget install Gyan.FFmpeg")
    audio = folder / "audio.wav"
    log.info("  Extracting audio...")
    subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-i", str(video), "-ac", "1", "-ar", "16000", str(audio)],
        check=True,
    )

    # 4. Transcribe
    log.info("  Transcribing (this can take a while on CPU)...")
    result = transcriber.transcribe(audio)
    text = result["text"].strip()
    segments = result.get("segments") or []

    if "srt" in outputs:
        write_srt(segments, folder / "subtitles.srt")

    # 5. Transliterate
    if "roman" in outputs and has_devanagari(text):
        (folder / "transcript_roman.txt").write_text(to_roman(text) + "\n", encoding="utf-8")
        if "srt" in outputs:
            write_srt(segments, folder / "subtitles_roman.srt", roman=True)
        log.info("  Devanagari detected -> wrote Roman transliteration")

    # transcript.txt is written last: its presence marks the video as finished.
    transcript_path.write_text(text + "\n", encoding="utf-8")

    # 6. Cleanup
    if not cfg.get("keep_audio", False):
        audio.unlink(missing_ok=True)
    if not cfg.get("keep_video", True):
        video.unlink(missing_ok=True)

    log.info("  Done: %s", transcript_path)
    return "done"


def main() -> int:
    parser = argparse.ArgumentParser(description="Video link -> Hinglish transcript")
    parser.add_argument("urls", nargs="*", help="Video link(s). If omitted, prompts or reads links.txt")
    parser.add_argument("--model", help="Override whisper_model from config.yaml")
    parser.add_argument("--language", help="Override language (hi | en | auto)")
    parser.add_argument("--links-file", help="Read links from this file instead of links.txt")
    parser.add_argument("--download-model", action="store_true",
                        help="Only make sure the configured Whisper model is in the models folder, then exit")
    args = parser.parse_args()

    setup_logging()
    cfg = load_config()
    if args.model:
        cfg["whisper_model"] = args.model
    if args.language:
        cfg["language"] = args.language
    models_dir = resolve_dir(cfg["models_dir"])

    if args.download_model:
        path = ensure_model(cfg["whisper_model"], models_dir)
        log.info("Whisper model ready: %s", path)
        return 0

    links = collect_links(args)
    if not links:
        return 0

    out_root = resolve_dir(cfg["output_dir"])
    out_root.mkdir(parents=True, exist_ok=True)
    log.info("=== Run started: %d link(s), model=%s, language=%s ===",
             len(links), cfg["whisper_model"], cfg.get("language"))

    summary = {"done": 0, "skipped": 0, "failed": 0}
    failures = []
    with Transcriber(cfg, models_dir) as transcriber:
        for i, url in enumerate(links, 1):
            log.info("[%d/%d] %s", i, len(links), url)
            try:
                summary[process_link(url, cfg, out_root, transcriber)] += 1
            except Exception as e:  # keep going with the next link
                summary["failed"] += 1
                failures.append(url)
                log.error("  FAILED: %s", e)
                log.debug("traceback", exc_info=True)

    log.info("=== Summary: %d done, %d skipped, %d failed ===",
             summary["done"], summary["skipped"], summary["failed"])
    for url in failures:
        log.info("  failed: %s", url)
    return 1 if summary["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
