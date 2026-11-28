"""Link-to-Transcript Pipeline.

Paste a video link (or fill links.txt) -> download, extract audio, transcribe to
Hinglish with Whisper, transliterate Devanagari to Roman, write SRT + metadata,
then turn the transcript into an ad script with a local llama.cpp model and a
versioned prompt (see scriptgen.py and prompts/).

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

import scriptgen

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "config.yaml"
LOG_PATH = BASE / "logs" / "pipeline.log"
LLAMA_LOG_PATH = BASE / "logs" / "llama-server.log"
PROMPTS_DIR = BASE / "prompts"

DEFAULTS = {
    "whisper_model": "medium",
    "whisper_device": "auto",
    "language": "hi",
    "hinglish_prompt": "Yeh baat Hinglish mein ho rahi hai, Hindi aur English words mix hain.",
    "outputs": ["txt", "roman", "srt", "metadata"],
    "keep_video": True,
    "keep_audio": False,
    "cookies_from_browser": "none",
    "update_ytdlp_on_run": True,
    "output_dir": "output",
    "models_dir": "models",
    "script": {
        "enabled": True,
        "prompt": "ad_script",
        "prompt_version": "latest",
        "source": "transcript.txt",
    },
    "llm": {
        "server_exe": "D:/llama.cpp/llama-server.exe",
        "model": "D:/models/Huihui-NeoHorse-1-4B-abliterated-Q4_K.gguf",
        "port": 8090,
        "gpu_layers": 99,
        "context": 16384,
        "kv_cache_type": "q8_0",
        "flash_attn": True,
        "max_tokens": 13000,
        "temperature": 0.7,
        "startup_timeout": 180,
        "request_timeout": 1800,
    },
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
    cfg = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    if CONFIG_PATH.is_file():
        with CONFIG_PATH.open(encoding="utf-8") as f:
            for k, v in (yaml.safe_load(f) or {}).items():
                if isinstance(cfg.get(k), dict) and isinstance(v, dict):
                    cfg[k].update(v)
                else:
                    cfg[k] = v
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


def resolve_device(setting: str) -> str:
    import torch

    setting = str(setting or "auto").lower()
    if setting == "cpu":
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    if setting == "cuda":
        raise RuntimeError("whisper_device is 'cuda' but PyTorch can't see a CUDA GPU. "
                           "Install the CUDA build of torch (see README) or set whisper_device: auto.")
    return "cpu"


# State inside the worker process (see Transcriber).
_worker_model = None


def _worker_transcribe(name: str, models_dir: str, device: str, audio: str, opts: dict) -> dict:
    global _worker_model
    import whisper

    if _worker_model is None:
        model = whisper.load_model(name, device="cpu", download_root=models_dir)
        if device == "cuda":
            # fp16 weights halve VRAM (medium: ~3 GB -> ~1.5 GB) so it fits a 4 GB card.
            # LayerNorm stays fp32 because Whisper's LayerNorm computes in float32.
            from torch import nn

            model.half()
            for m in model.modules():
                if isinstance(m, nn.LayerNorm):
                    m.float()
        _worker_model = model.to(device)
    result = _worker_model.transcribe(audio, fp16=(device == "cuda"), **opts)
    vram = 0
    if device == "cuda":
        import torch

        vram = torch.cuda.max_memory_allocated() / 2**20
    return {"text": result["text"], "segments": result.get("segments") or [], "vram_mb": vram}


class Transcriber:
    """Starts the Whisper model only when a video actually needs transcribing,
    reuses it for the rest of the run, and shuts it down when the run ends, even on
    errors or Ctrl+C. Use it as a context manager.

    The model runs in a separate worker process. When the worker exits, the OS
    frees all of its memory, including the CUDA context that PyTorch keeps even
    after empty_cache(), so the GPU is completely free for llama-server."""

    def __init__(self, cfg: dict, models_dir: Path):
        self.cfg = cfg
        self.models_dir = models_dir
        self.pool = None
        self.device = None

    def __enter__(self) -> "Transcriber":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        if self.pool is None:
            return
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.pool = None
        log.info("Whisper model shut down (worker exited, %s memory released).",
                 "GPU" if self.device == "cuda" else "RAM")

    def transcribe(self, audio: Path) -> dict:
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor

        name = self.cfg["whisper_model"]
        if self.pool is None:
            ensure_model(name, self.models_dir)
            self.device = resolve_device(self.cfg.get("whisper_device", "auto"))
            log.info("Starting Whisper '%s' on %s ...", name, self.device.upper())
            self.pool = ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"))
        lang = str(self.cfg.get("language") or "auto").lower()
        opts = {
            "language": None if lang == "auto" else lang,
            "initial_prompt": self.cfg.get("hinglish_prompt") or None,
        }
        result = self.pool.submit(
            _worker_transcribe, name, str(self.models_dir), self.device, str(audio), opts
        ).result()
        if self.device == "cuda":
            log.info("  Whisper peak GPU memory: %.0f MB", result["vram_mb"])
        return result


# --------------------------------------------------------------------------- pipeline
def process_link(url: str, cfg: dict, out_root: Path, transcriber: Transcriber) -> tuple[str, Path]:
    """Returns ('done' | 'skipped', folder). Raises on failure."""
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
        return "skipped", folder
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
            "whisper_device": cfg.get("whisper_device", "auto"),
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
    log.info("  Transcribing...")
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
    return "done", folder


def prompt_variables(cfg: dict, prompt: scriptgen.Prompt) -> dict:
    """Values for a prompt's {{NAME}} placeholders other than {{TRANSCRIPT}} (v5+ uses these)."""
    video = cfg.get("video") or {}
    if video.get("reuse_source_facts", True):
        facts = ("the raw content is the client's own material: keep its real facts and numbers (losses, hours, "
                 "litres, counts, steps) and change only the wording, so the ad is similar, not the same.")
    else:
        facts = ("the raw content is someone else's reel: keep the topic and story idea but change the wording, "
                 "examples, names and numbers.")
    known = {"HANDLE": video.get("handle", "@pehlaclick"), "CTA_KEYWORD": video.get("cta_keyword", "DHINDORA"),
             "FACTS_RULE": facts}
    return {k: v for k, v in known.items() if k in prompt.variables}


def run_scripts(folders: list[Path], cfg: dict, force: bool = False) -> list[Path]:
    """Generate ad scripts for these folders. Returns the folders that failed."""
    sc = cfg["script"]
    prompt = scriptgen.load_prompt(PROMPTS_DIR, sc["prompt"], sc.get("prompt_version", "latest"))
    log.info("=== Script stage: %d folder(s), prompt %s/%s ===", len(folders), prompt.name, prompt.version)
    summary = {"done": 0, "skipped": 0, "failed": 0}
    failures = []
    with scriptgen.LlamaServer(cfg["llm"], LLAMA_LOG_PATH) as server:
        for i, folder in enumerate(folders, 1):
            log.info("[%d/%d] %s", i, len(folders), folder.name)
            try:
                summary[scriptgen.generate_script(folder, prompt, server, sc["source"], force,
                                                  prompt_variables(cfg, prompt))] += 1
            except Exception as e:
                summary["failed"] += 1
                failures.append(folder)
                log.error("  FAILED: %s", e)
                log.debug("traceback", exc_info=True)
    log.info("=== Script summary: %d done, %d skipped, %d failed ===",
             summary["done"], summary["skipped"], summary["failed"])
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Video link -> Hinglish transcript")
    parser.add_argument("urls", nargs="*", help="Video link(s). If omitted, prompts or reads links.txt")
    parser.add_argument("--model", help="Override whisper_model from config.yaml")
    parser.add_argument("--language", help="Override language (hi | en | auto)")
    parser.add_argument("--links-file", help="Read links from this file instead of links.txt")
    parser.add_argument("--download-model", action="store_true",
                        help="Only make sure the configured Whisper model is in the models folder, then exit")
    parser.add_argument("--scripts-only", action="store_true",
                        help="Skip downloading; generate ad scripts for every transcript already in output/")
    parser.add_argument("--prompt-version", help="Prompt version to use, e.g. v2 (default: config, usually latest)")
    parser.add_argument("--force-script", action="store_true",
                        help="Regenerate the ad script even if one exists for this prompt version")
    parser.add_argument("--no-script", action="store_true", help="Transcribe only, skip the ad script stage")
    parser.add_argument("--list-prompts", action="store_true", help="Show available prompt versions, then exit")
    args = parser.parse_args()

    setup_logging()
    cfg = load_config()
    if args.model:
        cfg["whisper_model"] = args.model
    if args.language:
        cfg["language"] = args.language
    if args.prompt_version:
        cfg["script"]["prompt_version"] = args.prompt_version
    if args.no_script:
        cfg["script"]["enabled"] = False
    models_dir = resolve_dir(cfg["models_dir"])
    out_root = resolve_dir(cfg["output_dir"])

    if args.list_prompts:
        name = cfg["script"]["prompt"]
        active = scriptgen.load_prompt(PROMPTS_DIR, name, cfg["script"].get("prompt_version", "latest"))
        for v in scriptgen.list_versions(PROMPTS_DIR, name):
            log.info("%s/%s%s", name, v, "   <- active" if v == active.version else "")
        return 0

    if args.scripts_only:
        source = cfg["script"]["source"]
        folders = sorted(p.parent for p in out_root.glob(f"*/{source}"))
        if not folders:
            log.info("No %s files found in %s.", source, out_root)
            return 0
        return 1 if run_scripts(folders, cfg, args.force_script) else 0

    if args.download_model:
        path = ensure_model(cfg["whisper_model"], models_dir)
        log.info("Whisper model ready: %s", path)
        return 0

    links = collect_links(args)
    if not links:
        return 0

    out_root.mkdir(parents=True, exist_ok=True)
    log.info("=== Run started: %d link(s), model=%s, language=%s ===",
             len(links), cfg["whisper_model"], cfg.get("language"))

    summary = {"done": 0, "skipped": 0, "failed": 0}
    failures = []
    ready_folders: list[Path] = []
    with Transcriber(cfg, models_dir) as transcriber:
        for i, url in enumerate(links, 1):
            log.info("[%d/%d] %s", i, len(links), url)
            try:
                status, folder = process_link(url, cfg, out_root, transcriber)
                summary[status] += 1
                ready_folders.append(folder)
            except Exception as e:  # keep going with the next link
                summary["failed"] += 1
                failures.append(url)
                log.error("  FAILED: %s", e)
                log.debug("traceback", exc_info=True)

    log.info("=== Summary: %d done, %d skipped, %d failed ===",
             summary["done"], summary["skipped"], summary["failed"])
    for url in failures:
        log.info("  failed: %s", url)

    # Whisper is shut down by now, so the LLM gets the memory to itself.
    script_failures = []
    if cfg["script"].get("enabled", True) and ready_folders:
        script_failures = run_scripts(ready_folders, cfg, args.force_script)
    return 1 if summary["failed"] or script_failures else 0


if __name__ == "__main__":
    sys.exit(main())
