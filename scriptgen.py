"""Transcript -> ad script, using a local llama.cpp model and a versioned prompt.

Prompts live in prompts/<name>/v<N>.txt and contain a {{TRANSCRIPT}} placeholder.
A version file is never edited after it has been used: to change the prompt,
copy the newest file to the next number (v2.txt), edit that, and note why in
prompts/<name>/CHANGELOG.md. Each output records which prompt version and
which exact prompt text (SHA-256) produced it, so every script can be traced
back to the words that made it.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import socket
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger("pipeline")

PLACEHOLDER = "{{TRANSCRIPT}}"
VERSION_RE = re.compile(r"^v(\d+)\.txt$")


# --------------------------------------------------------------------------- prompts
class Prompt:
    def __init__(self, name: str, version: str, path: Path):
        self.name = name
        self.version = version
        self.path = path
        self.text = path.read_text(encoding="utf-8")
        if PLACEHOLDER not in self.text:
            raise SystemExit(f"Prompt {path} has no {PLACEHOLDER} placeholder.")
        self.sha256 = hashlib.sha256(self.text.encode("utf-8")).hexdigest()

    @property
    def tag(self) -> str:
        return f"{self.name}_{self.version}"

    def render(self, transcript: str) -> str:
        return self.text.replace(PLACEHOLDER, transcript.strip())


def list_versions(prompts_dir: Path, name: str) -> list[str]:
    folder = prompts_dir / name
    found = []
    for p in folder.glob("v*.txt"):
        m = VERSION_RE.match(p.name)
        if m:
            found.append((int(m.group(1)), p.stem))
    return [v for _, v in sorted(found)]


def load_prompt(prompts_dir: Path, name: str, version: str) -> Prompt:
    versions = list_versions(prompts_dir, name)
    if not versions:
        raise SystemExit(f"No prompt versions found in {prompts_dir / name} (expected v1.txt, v2.txt, ...).")
    version = str(version or "latest").lower()
    if version == "latest":
        version = versions[-1]
    elif not version.startswith("v"):
        version = f"v{version}"
    if version not in versions:
        raise SystemExit(f"Prompt '{name}' has no version {version}. Available: {', '.join(versions)}")
    return Prompt(name, version, prompts_dir / name / f"{version}.txt")


# --------------------------------------------------------------------------- llama.cpp server
def _port_open(host: str, port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


class LlamaServer:
    """Starts llama-server only when a script actually needs generating, reuses it
    for the rest of the run, and stops it (frees VRAM) when the run ends, even on
    errors or Ctrl+C. If a server is already listening on the port, it is used
    as-is and left running. Use it as a context manager."""

    def __init__(self, llm: dict, log_path: Path):
        self.llm = llm
        self.log_path = log_path
        self.host = "127.0.0.1"
        self.port = int(llm.get("port", 8090))
        self.proc: subprocess.Popen | None = None
        self.ready = False
        self._log_file = None

    def __enter__(self) -> "LlamaServer":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    @property
    def base(self) -> str:
        return f"http://{self.host}:{self.port}"

    def _healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base}/health", timeout=2) as r:
                return r.status == 200
        except (urllib.error.URLError, OSError):
            return False

    def start(self) -> None:
        if self.ready:
            return
        if _port_open(self.host, self.port):
            if not self._healthy():
                raise RuntimeError(f"Port {self.port} is in use by something that is not a ready llama-server. "
                                   f"Change llm.port in config.yaml.")
            log.info("Using llama-server already running on port %d (it will be left running).", self.port)
            self.ready = True
            return

        exe = Path(self.llm["server_exe"])
        model = Path(self.llm["model"])
        if not exe.is_file():
            raise RuntimeError(f"llama-server not found: {exe}")
        if not model.is_file():
            raise RuntimeError(f"Model file not found: {model}")
        cmd = [
            str(exe), "-m", str(model),
            "--host", self.host, "--port", str(self.port),
            "-ngl", str(self.llm.get("gpu_layers", 99)),
            "-c", str(self.llm.get("context", 8192)),
            "-np", "1",
        ]
        if self.llm.get("flash_attn", True):
            cmd += ["-fa", "on"]
        kv = self.llm.get("kv_cache_type")  # q8_0 halves KV memory vs the default f16
        if kv:
            cmd += ["-ctk", str(kv), "-ctv", str(kv)]
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._log_file = self.log_path.open("a", encoding="utf-8")
        self._log_file.write(f"\n=== {datetime.now().isoformat(timespec='seconds')} {' '.join(cmd)}\n")
        self._log_file.flush()
        log.info("Starting llama-server with %s ...", model.name)
        self.proc = subprocess.Popen(
            cmd, stdout=self._log_file, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        deadline = time.monotonic() + float(self.llm.get("startup_timeout", 180))
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"llama-server exited during startup (code {self.proc.returncode}). "
                                   f"See {self.log_path}")
            if self._healthy():
                self.ready = True
                log.info("llama-server started on port %d.", self.port)
                return
            time.sleep(1)
        self.close()
        raise RuntimeError(f"llama-server did not become ready in time. See {self.log_path}")

    def close(self) -> None:
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
            self.proc = None
            log.info("llama-server shut down (memory released).")
        if self._log_file is not None:
            self._log_file.close()
            self._log_file = None
        self.ready = False

    def chat(self, prompt: str) -> dict:
        self.start()
        body = {
            "messages": [{"role": "user", "content": prompt}],
            "temperature": float(self.llm.get("temperature", 0.7)),
            "max_tokens": int(self.llm.get("max_tokens", 6000)),
        }
        req = urllib.request.Request(
            f"{self.base}/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        timeout = float(self.llm.get("request_timeout", 1800))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"llama-server returned HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")


# --------------------------------------------------------------------------- generation
THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


def generate_script(folder: Path, prompt: Prompt, server: LlamaServer, source_name: str,
                    force: bool = False) -> str:
    """Write <folder>/<prompt>_<version>.txt from the folder's transcript.
    Returns 'done' or 'skipped'. Raises on failure."""
    source = folder / source_name
    if not source.is_file():
        raise RuntimeError(f"No {source_name} in {folder}")
    out_txt = folder / f"{prompt.tag}.txt"
    out_meta = folder / f"{prompt.tag}.json"

    transcript = source.read_text(encoding="utf-8")
    source_sha = hashlib.sha256(transcript.encode("utf-8")).hexdigest()

    if out_txt.is_file() and not force:
        old = {}
        if out_meta.is_file():
            old = json.loads(out_meta.read_text(encoding="utf-8"))
        if old.get("prompt_sha256") != prompt.sha256:
            log.warning("  %s was made from different prompt text (was %s edited after use?). Regenerating. "
                        "Tip: save prompt changes as a new version file instead.", out_txt.name, prompt.path.name)
        elif old.get("source_sha256", source_sha) != source_sha:
            log.info("  %s changed since %s was made. Regenerating.", source_name, out_txt.name)
        else:
            log.info("  Skipped: %s already exists", out_txt.name)
            return "skipped"
    log.info("  Generating %s with prompt %s/%s ...", out_txt.name, prompt.name, prompt.version)
    started = time.monotonic()
    resp = server.chat(prompt.render(transcript))
    choice = resp["choices"][0]
    content = THINK_RE.sub("", choice["message"].get("content") or "").strip()
    if not content:
        raise RuntimeError(f"Model returned no text (finish_reason={choice.get('finish_reason')}). "
                           f"Try raising llm.max_tokens / llm.context in config.yaml.")
    if choice.get("finish_reason") == "length":
        log.warning("  Output hit the token limit and may be cut off. Raise llm.max_tokens / llm.context.")

    out_txt.write_text(content + "\n", encoding="utf-8")
    usage = resp.get("usage") or {}
    meta = {
        "prompt_name": prompt.name,
        "prompt_version": prompt.version,
        "prompt_file": f"prompts/{prompt.name}/{prompt.path.name}",
        "prompt_sha256": prompt.sha256,
        "source_file": source_name,
        "source_sha256": source_sha,
        "model": Path(server.llm["model"]).name,
        "temperature": server.llm.get("temperature", 0.7),
        "max_tokens": server.llm.get("max_tokens", 6000),
        "finish_reason": choice.get("finish_reason"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "seconds": round(time.monotonic() - started, 1),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    out_meta.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("  Done: %s (%s tokens, %.0fs)", out_txt, usage.get("completion_tokens"), meta["seconds"])
    return "done"
