"""Voiceover stage for the Remotion video.

Reads video/voiceover.json, makes one audio clip per scene with the provider set in
config.yaml (voice: section), measures each clip, and writes video/src/timing.json
so every scene in the video lasts as long as its voice line.

Usage:  python voice.py            -> clinic video (voiceover.json)
        python voice.py pehla      -> PehlaClick video (voiceover_pehla.json)
        python voice.py clinic_pehla system cta  -> redo only those scenes, keep the rest

Providers:
  jugnu       local open model (Jugnu Pocket TTS, Hindi/English/Hinglish). Clones the voice in
              voice.jugnu_reference (5-15 s clean WAV of a voice you have consent to use).
  edge        free Microsoft neural voices (hi-IN-MadhurNeural / hi-IN-SwaraNeural). Needs internet.
  elevenlabs  paid, best quality. Needs ELEVENLABS_API_KEY in the environment or in .env.
  none        no voice; scenes use the 'seconds' values from voiceover.json.
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
VIDEO = ROOT / "video"
AUDIO_DIR = VIDEO / "public" / "audio"

DEFAULTS = {
    "provider": "edge",
    "edge_voice": "hi-IN-MadhurNeural",
    "edge_rate": "+8%",
    "elevenlabs_voice_id": "",
    "elevenlabs_model": "eleven_v4_turbo",
    "jugnu_model": "lite",          # lite (89M, fastest) | base (165M, better)
    "jugnu_reference": "voices/my_voice.wav",
    "jugnu_temperature": None,
    "jugnu_speed": 1.0,             # 1.15 = 15% faster, pitch unchanged
    "pad_seconds": 0.6,      # silence after each line before the next scene
    "min_seconds": 3.0,
}


def load_cfg() -> dict:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")) or {}
    return {**DEFAULTS, **(cfg.get("voice") or {})}


def env_key(name: str) -> str:
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"')
    return ""


def duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


async def edge_tts(text: str, out: Path, cfg: dict) -> None:
    import edge_tts
    await edge_tts.Communicate(text, cfg["edge_voice"], rate=cfg["edge_rate"]).save(str(out))


def elevenlabs_tts(text: str, out: Path, cfg: dict) -> None:
    key = env_key("ELEVENLABS_API_KEY")
    if not key or not cfg["elevenlabs_voice_id"]:
        sys.exit("ElevenLabs needs ELEVENLABS_API_KEY (environment or .env) and voice.elevenlabs_voice_id in config.yaml.")
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['elevenlabs_voice_id']}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": cfg["elevenlabs_model"], "language_code": "hi"}).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        out.write_bytes(r.read())


class JugnuVoice:
    """Loads the model and the cloned voice once, then speaks each line."""

    def __init__(self, cfg: dict):
        import warnings
        warnings.filterwarnings("ignore", message=".*symlinks.*")
        from jugnu_tts import Jugnu
        ref = Path(cfg["jugnu_reference"])
        ref = ref if ref.is_absolute() else ROOT / ref
        if not ref.exists():
            sys.exit(f"Jugnu needs a reference clip: put 5-15 s of clean speech at {ref} "
                     "(or set voice.jugnu_reference in config.yaml).")
        print(f"  loading Jugnu '{cfg['jugnu_model']}' and cloning {ref.name} ...")
        self.tts = Jugnu(cfg["jugnu_model"], temperature=cfg["jugnu_temperature"])
        self.voice = self.tts.clone(ref)
        self.speed = float(cfg["jugnu_speed"])

    def speak(self, text: str, out: Path) -> None:
        wav = out.with_suffix(".wav")
        self.tts.speak(text, self.voice, out=wav)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", f"atempo={self.speed},loudnorm=I=-16:TP=-1.5",
                        "-ar", "44100", "-b:a", "160k", str(out)], check=True)
        wav.unlink()


def main() -> None:
    cfg = load_cfg()
    provider = cfg["provider"]
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    only = set(sys.argv[2:])
    suffix = f"_{name}" if name else ""
    scenes = json.loads((VIDEO / f"voiceover{suffix}.json").read_text(encoding="utf-8"))["scenes"]
    timing_file = VIDEO / "src" / f"timing{suffix}.json"
    audio_dir = AUDIO_DIR / name if name else AUDIO_DIR

    if provider == "none":
        timing_file.write_text(json.dumps({"audio": False, "scenes": {}}, indent=2), encoding="utf-8")
        print("Voice: none. Scenes use the default lengths.")
        return

    audio_dir.mkdir(parents=True, exist_ok=True)
    timing: dict[str, float] = {}
    if only and timing_file.exists():
        timing = json.loads(timing_file.read_text(encoding="utf-8")).get("scenes", {})
    jugnu = JugnuVoice(cfg) if provider == "jugnu" else None
    for s in scenes:
        if only and s["id"] not in only:
            continue
        out = audio_dir / f"{s['id']}.mp3"
        print(f"  [{provider}] {s['id']}")
        if provider == "edge":
            asyncio.run(edge_tts(s["tts"], out, cfg))
        elif provider == "jugnu":
            jugnu.speak(s["tts"], out)
        elif provider == "elevenlabs":
            elevenlabs_tts(s["tts"], out, cfg)
        else:
            sys.exit(f"Unknown voice.provider '{provider}' in config.yaml (jugnu | edge | elevenlabs | none).")
        timing[s["id"]] = round(max(cfg["min_seconds"], duration(out) + cfg["pad_seconds"]), 2)

    timing_file.write_text(json.dumps({"audio": True, "provider": provider, "scenes": timing}, indent=2), encoding="utf-8")
    print(f"Voice done: {len(timing)} clips, {sum(timing.values()):.1f}s total.")


if __name__ == "__main__":
    main()
