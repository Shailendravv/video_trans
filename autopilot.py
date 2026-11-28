"""Link or topic -> finished PehlaClick reel, fully automatic.

    python autopilot.py "https://www.instagram.com/reel/..."     # a reel you own
    python autopilot.py "AI chatbot for restaurants"              # a topic
    python autopilot.py output/topic_ai_chatbot_...  --from voice # resume / redo a job
    python autopilot.py                                           # asks; Enter = every line of links.txt

Steps per job (each skips itself when its output is up to date):
  source   link -> download + Whisper transcript (pipeline.py) | topic -> brief.txt
  script   local llama.cpp model + prompts/ad_script/v5 -> ad_script_v5.txt
  plan     Groq (local fallback) + prompts/scene_plan -> validated video_plan.json   (planner.py)
  review   optional pause to edit video_plan.json (video.review / --review)
  voice    Jugnu in your cloned voice + Whisper check -> audio/*.mp3, timing.json    (voice.py)
  render   Remotion PehlaDynamic -> video_pehlaclick.mp4
  caption  post_caption.txt

Only process videos you made or have rights to.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import llm
import pipeline
import planner
import scriptgen

ROOT = pipeline.BASE
VIDEO_DIR = ROOT / "video"
STEPS = ["source", "script", "plan", "review", "voice", "render", "caption"]
REDO_CHOICES = ["script", "plan", "voice", "render", "caption"]

log = logging.getLogger("pipeline")


# --------------------------------------------------------------------------- helpers
def sha(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def is_link(text: str) -> bool:
    return bool(re.match(r"^https?://", text.strip(), re.IGNORECASE))


def slug(text: str, n: int = 40) -> str:
    return pipeline.safe_name(text.lower())[:n].strip("_") or "topic"


def read_json(path: Path, default=None):
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


class Job:
    """One video: its folder plus job.json, which records each step's status."""

    def __init__(self, folder: Path, kind: str, source_input: str):
        self.folder = folder
        self.kind = kind
        self.path = folder / "job.json"
        self.data = read_json(self.path, {}) or {}
        self.data.setdefault("input", source_input)
        self.data.setdefault("kind", kind)
        self.data.setdefault("created_at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
        self.data.setdefault("steps", {})

    def step(self, name: str) -> dict:
        return self.data["steps"].get(name, {})

    def record(self, name: str, status: str, started: float, **extra) -> None:
        self.data["steps"][name] = {"status": status, "seconds": round(time.monotonic() - started, 1),
                                    "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **extra}
        self.save()

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        write_json(self.path, self.data)

    @property
    def source_file(self) -> Path:
        return self.folder / ("transcript.txt" if (self.folder / "transcript.txt").is_file() else "brief.txt")


# --------------------------------------------------------------------------- steps
def step_source(entry: str, cfg: dict, out_root: Path) -> Job:
    """Resolve the input to a job folder, downloading + transcribing a link if needed."""
    entry = entry.strip()
    started = time.monotonic()
    if is_link(entry):
        log.info("Link: %s", entry)
        with pipeline.Transcriber(cfg, pipeline.resolve_dir(cfg["models_dir"])) as tr:   # Whisper exits here, VRAM freed
            status, folder = pipeline.process_link(entry, cfg, out_root, tr)
        job = Job(folder, "link", entry)
        job.record("source", status, started, file="transcript.txt")
        return job

    as_path = Path(entry)
    for cand in (as_path, out_root / entry):
        if cand.is_dir() and ((cand / "job.json").is_file() or (cand / "transcript.txt").is_file() or (cand / "brief.txt").is_file()):
            folder = cand.resolve()
            kind = "link" if (folder / "transcript.txt").is_file() else "topic"
            log.info("Job folder: %s", folder)
            return Job(folder, kind, entry)

    folder = out_root / f"topic_{slug(entry)}_{datetime.now().strftime('%Y%m%d-%H%M')}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "brief.txt").write_text(entry + "\n", encoding="utf-8")
    log.info("Topic: %s", entry)
    log.info("  Folder: %s", folder)
    job = Job(folder, "topic", entry)
    job.record("source", "done", started, file="brief.txt")
    return job


def step_script(job: Job, cfg: dict, server: scriptgen.LlamaServer, force: bool,
                groq: llm.GroqClient | None) -> Path:
    started = time.monotonic()
    v = cfg.get("video", {})
    prompt = scriptgen.load_prompt(pipeline.PROMPTS_DIR, v.get("script_prompt", "ad_script"), v.get("script_version", "v6"))
    cloud = groq if v.get("script_backend", "groq") == "groq" else None
    status = scriptgen.generate_script(job.folder, prompt, server, job.source_file.name, force,
                                       pipeline.prompt_variables(cfg, prompt), cloud=cloud,
                                       cloud_max_tokens=int((cfg.get("groq") or {}).get("script_max_tokens", 5000)))
    out = job.folder / f"{prompt.tag}.txt"
    meta = read_json(job.folder / f"{prompt.tag}.json", {}) or {}
    job.record("script", status, started, file=out.name, prompt=f"{prompt.name}/{prompt.version}",
               backend=meta.get("backend"), model=meta.get("model"))
    return out


def step_plan(job: Job, cfg: dict, script_file: Path, server: scriptgen.LlamaServer, force: bool,
              groq: llm.GroqClient) -> None:
    started = time.monotonic()
    pcfg = cfg.get("planner", {})
    makers = {"groq": lambda: groq, "local": lambda: llm.LocalClient(server, bool(pcfg.get("local_thinking", False)),
                                                   pcfg.get("local_max_tokens", 6000))}
    order = [pcfg.get("backend", "groq")]
    if pcfg.get("fallback", "local") not in ("none", "", None, order[0]):
        order.append(pcfg["fallback"])
    clients = [makers[name]() for name in order if name in makers]
    source_text = (job.folder / "transcript.txt").read_text(encoding="utf-8") if job.kind == "link" else ""
    status = planner.make_plan(job.folder, cfg, script_file.read_text(encoding="utf-8"), source_text, clients, force)
    meta = read_json(job.folder / planner.META_FILE, {})
    job.record("plan", status, started, file=planner.PLAN_FILE, backend=meta.get("backend"), model=meta.get("model"))


def step_review(job: Job, cfg: dict) -> None:
    started = time.monotonic()
    plan_path = job.folder / planner.PLAN_FILE
    source_text = (job.folder / "transcript.txt").read_text(encoding="utf-8") if job.kind == "link" else ""
    while True:
        plan = planner.load_plan(job.folder)
        print("\n--- Scene plan:", plan.get("title", ""), "---")
        for i, s in enumerate(plan["scenes"], 1):
            print(f"{i:2d}. {s['template']:13s} {s['badge']:14s} {s['tts']}")
        try:
            os.startfile(str(plan_path))  # type: ignore[attr-defined]  (Windows: opens in the default editor)
        except (AttributeError, OSError):
            pass
        answer = input(f"\nEdit {plan_path.name} if you like, save it, then press Enter to continue (q = stop this job): ").strip().lower()
        if answer == "q":
            job.record("review", "stopped", started)
            raise RuntimeError("Stopped at review.")
        try:
            edited = json.loads(plan_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"  {plan_path.name} is not valid JSON now ({e}). Fix it and press Enter again.")
            continue
        scripts = sorted(job.folder.glob("ad_script_v*.txt"), key=lambda f: f.stat().st_mtime)
        script = scripts[-1].read_text(encoding="utf-8") if scripts else ""
        fixed, rep = planner.validate(edited, cfg, source_text, script=script)
        if rep.errors:
            print("  Please fix these and press Enter again:")
            for e in rep.errors:
                print("   -", e)
            continue
        write_json(plan_path, fixed)
        job.record("review", "done", started)
        return


def step_voice(job: Job, cfg: dict, force: bool) -> None:
    started = time.monotonic()
    plan = planner.load_plan(job.folder)
    vo = {"scenes": [{"id": s["id"], "badge": s["badge"], "seconds": s["seconds"], "tts": s["tts"]} for s in plan["scenes"]]}
    vo_path, timing_path, audio = job.folder / "voiceover.json", job.folder / "timing.json", job.folder / "audio"
    voice_cfg = cfg.get("voice", {})
    cfg_sha = sha(voice_cfg)
    old_vo = read_json(vo_path, {"scenes": []})
    old_tts = {s["id"]: s["tts"] for s in old_vo["scenes"]}
    timing = read_json(timing_path, {}) or {}

    if voice_cfg.get("provider") == "none":
        changed = [s["id"] for s in vo["scenes"]]
    elif force or not timing_path.is_file() or job.step("voice").get("config_sha256") != cfg_sha:
        changed = [s["id"] for s in vo["scenes"]]
    else:
        changed = [s["id"] for s in vo["scenes"]
                   if old_tts.get(s["id"]) != s["tts"] or not (audio / f"{s['id']}.mp3").is_file()
                   or s["id"] not in timing.get("scenes", {})]
    write_json(vo_path, vo)
    if not changed:
        log.info("  Skipped: all %d voice clips are up to date", len(vo["scenes"]))
        job.record("voice", "skipped", started, config_sha256=cfg_sha)
        return
    partial = len(changed) < len(vo["scenes"])
    log.info("  Voice: %s ...", f"{len(changed)} changed line(s)" if partial else f"{len(changed)} lines")
    cmd = [sys.executable, str(ROOT / "voice.py"), "--job", str(job.folder)] + (changed if partial else [])
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    # A separate process: when it exits, Jugnu's and Whisper's GPU memory is released.
    res = subprocess.run(cmd, cwd=str(ROOT), env=env)
    if res.returncode != 0:
        raise RuntimeError(f"voice.py failed (exit {res.returncode})")
    qa = read_json(job.folder / "voice_qa.json", {}) or {}
    weak = [k for k, v in qa.items() if not v.get("passed", True)]
    if weak:
        log.warning("  Voice check still low for: %s (listen to these; redo with: autopilot.py \"%s\" --from voice, "
                    "or python voice.py --job \"%s\" %s)", ", ".join(weak), job.folder.name, job.folder, " ".join(weak))
    job.record("voice", "done", started, config_sha256=cfg_sha, weak_lines=weak)


def ensure_node_modules() -> None:
    if (VIDEO_DIR / "node_modules").is_dir():
        return
    npm = shutil.which("npm")
    if not npm:
        raise RuntimeError("npm not found. Install Node.js 22+ to render videos.")
    log.info("  Installing the video tools (npm install, first time only) ...")
    subprocess.run([npm, "install"], cwd=str(VIDEO_DIR), check=True)


def probe(mp4: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                          "-of", "json", str(mp4)], capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    return {"width": video.get("width"), "height": video.get("height"),
            "audio": any(s.get("codec_type") == "audio" for s in data.get("streams", [])),
            "duration": round(float(data.get("format", {}).get("duration", 0)), 2)}


def step_render(job: Job, cfg: dict, force: bool) -> Path:
    started = time.monotonic()
    v = cfg.get("video", {})
    plan = planner.load_plan(job.folder)
    timing = read_json(job.folder / "timing.json", {}) or {}
    has_audio = bool(timing.get("audio"))
    job_key = pipeline.safe_name(job.folder.name)
    clips = {s["id"]: job.folder / "audio" / f"{s['id']}.mp3" for s in plan["scenes"]}
    scenes = []
    for s in plan["scenes"]:
        audio_ok = has_audio and s["id"] in timing.get("scenes", {}) and clips[s["id"]].is_file()
        scenes.append({"id": s["id"], "template": s["template"], "badge": s["badge"],
                       "seconds": timing["scenes"][s["id"]] if audio_ok else s["seconds"],
                       "hasAudio": audio_ok, "tts": s["tts"], "props": s["props"]})
    props = {"audioBase": f"jobs/{job_key}", "scenes": scenes}
    props_path = job.folder / "render_props.json"
    write_json(props_path, props)
    out = job.folder / v.get("output_name", "video_pehlaclick.mp4")
    audio_sig = [(k, p.stat().st_size, int(p.stat().st_mtime)) for k, p in clips.items() if p.is_file()]
    render_sha = sha(props, audio_sig, v.get("composition", "PehlaDynamic"))
    if out.is_file() and not force and job.step("render").get("inputs_sha256") == render_sha:
        log.info("  Skipped: %s is up to date", out.name)
        job.record("render", "skipped", started, inputs_sha256=render_sha, file=out.name)
        return out

    ensure_node_modules()
    public = VIDEO_DIR / "public" / "jobs" / job_key
    if public.exists():
        shutil.rmtree(public)
    public.mkdir(parents=True)
    for s in scenes:
        if s["hasAudio"]:
            shutil.copy2(clips[s["id"]], public / f"{s['id']}.mp3")
    npx = shutil.which("npx")
    if not npx:
        raise RuntimeError("npx not found. Install Node.js 22+ to render videos.")
    total = sum(s["seconds"] for s in scenes)
    log.info("  Rendering %s (%d scenes, %.0fs) ...", out.name, len(scenes), total)
    tmp = out.with_name(out.stem + ".rendering.mp4")
    cmd = [npx, "remotion", "render", v.get("composition", "PehlaDynamic"),
           os.path.relpath(tmp, VIDEO_DIR), f"--props={os.path.relpath(props_path, VIDEO_DIR)}", "--log=error"]
    try:
        res = subprocess.run(cmd, cwd=str(VIDEO_DIR))
        if res.returncode != 0:
            raise RuntimeError(f"Remotion render failed (exit {res.returncode})")
    finally:
        if not v.get("keep_render_audio", False):
            shutil.rmtree(public, ignore_errors=True)
    tmp.replace(out)

    info = probe(out)
    problems = []
    if (info["width"], info["height"]) != (1080, 1920):
        problems.append(f"size {info['width']}x{info['height']}")
    if has_audio and not info["audio"]:
        problems.append("no audio stream")
    if abs(info["duration"] - total) > 0.5:
        problems.append(f"duration {info['duration']}s, expected {total:.1f}s")
    if problems:
        log.warning("  Check the video: %s", "; ".join(problems))
    log.info("  Done: %s (%.1fs, %sx%s%s)", out, info["duration"], info["width"], info["height"], ", with voice" if info["audio"] else "")
    job.record("render", "done", started, inputs_sha256=render_sha, file=out.name, video=info, problems=problems)
    return out


def step_caption(job: Job, cfg: dict) -> Path:
    started = time.monotonic()
    plan = planner.load_plan(job.folder)
    v = cfg.get("video", {})
    keyword = str(v.get("cta_keyword", "DHINDORA"))
    caption = (plan.get("caption") or plan.get("title") or "").replace("*", "").strip()
    lines = [caption, ""]
    if keyword.lower() not in caption.lower():
        lines += [f"DM \"{keyword}\" · follow {v.get('handle', '@pehlaclick')}", ""]
    lines.append(" ".join(plan.get("hashtags", [])))
    if (cfg.get("voice") or {}).get("provider") == "jugnu":
        lines += ["", "Voice: Jugnu Pocket TTS, altslate labs"]
    out = job.folder / "post_caption.txt"
    out.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    job.record("caption", "done", started, file=out.name)
    return out


# --------------------------------------------------------------------------- job runner
def run_job(entry: str, cfg: dict, out_root: Path, args: argparse.Namespace) -> tuple[str, Path | None]:
    job = step_source(entry, cfg, out_root)
    try:
        return _run_steps(job, cfg, args)
    except Exception as e:
        job.data["failed"] = {"error": str(e), "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        job.save()
        raise


def _run_steps(job: Job, cfg: dict, args: argparse.Namespace) -> tuple[str, Path | None]:
    job.data.pop("failed", None)
    redo_from = STEPS.index(args.redo_from) if args.redo_from else len(STEPS)
    force = lambda name: STEPS.index(name) >= redo_from  # noqa: E731

    groq = llm.GroqClient(cfg.get("groq"))   # one client for script + plan, so per-minute pacing covers both
    with scriptgen.LlamaServer(cfg["llm"], pipeline.LLAMA_LOG_PATH) as server:   # started only if needed
        log.info("[script] ad script")
        script_file = step_script(job, cfg, server, force("script"), groq)
        log.info("[plan] scene plan")
        step_plan(job, cfg, script_file, server, force("plan"), groq)
    # llama-server is stopped here, so the GPU is free for the voice model

    review = cfg.get("video", {}).get("review", False) if args.review is None else args.review
    if review:
        log.info("[review] waiting for you")
        step_review(job, cfg)
    log.info("[voice] voiceover")
    step_voice(job, cfg, force("voice"))
    out = None
    if not args.no_render:
        log.info("[render] video")
        out = step_render(job, cfg, force("render"))
    step_caption(job, cfg)
    job.data["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    job.data["output"] = out.name if out else None
    job.save()
    return "done", out or job.folder


def collect_inputs(args: argparse.Namespace) -> list[str]:
    if args.inputs:
        # several bare words are one topic (autopilot.py AI chatbot for restaurants); links stay separate
        if len(args.inputs) > 1 and not args.each and not any(is_link(a) for a in args.inputs):
            return [" ".join(args.inputs)]
        return args.inputs
    links_file = Path(args.links_file) if args.links_file else ROOT / "links.txt"
    if not links_file.is_absolute():
        links_file = ROOT / links_file
    if args.links_file:
        return pipeline.read_links_file(links_file)
    try:
        typed = input("Paste a link or type a topic (Enter = everything in links.txt): ").strip()
    except EOFError:
        typed = ""
    if typed:
        return [typed]
    items = pipeline.read_links_file(links_file)
    if not items:
        log.info("Nothing entered and %s is empty.", links_file.name)
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description="Link or topic -> finished PehlaClick reel")
    parser.add_argument("inputs", nargs="*", help="Link(s), a topic (several words are joined), or a job folder")
    parser.add_argument("--each", action="store_true", help="Treat every argument as its own topic instead of joining them")
    parser.add_argument("--links-file", help="Read links/topics from this file (one per line)")
    parser.add_argument("--review", dest="review", action="store_true", default=None, help="Pause to edit the scene plan")
    parser.add_argument("--no-review", dest="review", action="store_false", help="Don't pause, even if config says so")
    parser.add_argument("--from", dest="redo_from", choices=REDO_CHOICES, help="Redo this step and every step after it")
    parser.add_argument("--force", action="store_true", help="Redo every step except the download (same as --from script)")
    parser.add_argument("--no-render", action="store_true", help="Stop after the voiceover")
    args = parser.parse_args()
    if args.force and not args.redo_from:
        args.redo_from = "script"

    pipeline.setup_logging()
    cfg = pipeline.load_config()
    out_root = pipeline.resolve_dir(cfg["output_dir"])
    inputs = collect_inputs(args)
    if not inputs:
        return 0

    results = []
    for i, entry in enumerate(inputs, 1):
        log.info("=== [%d/%d] %s ===", i, len(inputs), entry)
        started = time.monotonic()
        try:
            status, where = run_job(entry, cfg, out_root, args)
            results.append((entry, status, where))
            log.info("=== Finished in %.0f min: %s ===", (time.monotonic() - started) / 60, where)
        except KeyboardInterrupt:
            log.info("Stopped by you.")
            return 130
        except Exception as e:  # noqa: BLE001 - one bad job must not stop the batch
            log.error("  FAILED: %s", e)
            log.debug("traceback", exc_info=True)
            results.append((entry, "failed", None))
    if len(results) > 1:
        log.info("=== Summary ===")
        for entry, status, where in results:
            log.info("  %-7s %s%s", status, entry, f" -> {where}" if where else "")
    return 1 if any(s == "failed" for _, s, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
