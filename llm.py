"""One chat interface over two backends: Groq (cloud) and the local llama.cpp server.

Groq's free plan has daily limits per model (qwen/qwen3.8-27b: 1,000 requests and
200,000 tokens per day). Every Groq response's token usage is added to
logs/groq_usage.json, keyed by UTC date. Before each call the client checks the
day's total against groq.daily_token_budget / daily_request_budget in config.yaml
and refuses (BudgetExceeded) when the call could go over, so the caller can switch
to the local model instead of hitting the limit.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
USAGE_PATH = ROOT / "logs" / "groq_usage.json"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)

log = logging.getLogger("pipeline")

GROQ_DEFAULTS = {
    "model": "qwen/qwen3.8-27b",
    "temperature": 0.5,
    "max_tokens": 4000,
    "timeout": 120,
    "reasoning_effort": "none",       # thinking tokens count toward the daily limit
    "daily_token_budget": 190000,     # free plan: 200,000 tokens/day
    "daily_request_budget": 950,      # free plan: 1,000 requests/day
    "max_wait_seconds": 90,           # per-minute limits reset within 60 s; wait that out instead of switching models
}

TRY_AGAIN_RE = re.compile(r"try again in ((?:\d+(?:\.\d+)?(?:h|ms|m|s))+)", re.IGNORECASE)
LIMIT_RE = re.compile(r"Limit (\d+), Used (\d+), Requested (\d+)")
DURATION_RE = re.compile(r"(?:(\d+(?:\.\d+)?)h)?(?:(\d+(?:\.\d+)?)m(?!s))?(?:(\d+(?:\.\d+)?)s)?(?:(\d+(?:\.\d+)?)ms)?$")


def parse_reset(value: str | None) -> float | None:
    """Groq reset headers look like '7.66s', '2m59.56s', '1h2m3s' or '250ms'. Returns seconds."""
    if not value:
        return None
    value = value.strip()
    try:
        return float(value)
    except ValueError:
        pass
    m = DURATION_RE.match(value)
    if not m or not any(m.groups()):
        return None
    h, mins, s, ms = (float(g) if g else 0.0 for g in m.groups())
    return h * 3600 + mins * 60 + s + ms / 1000


class LLMError(RuntimeError):
    """The backend could not produce an answer."""


class BudgetExceeded(LLMError):
    """Today's Groq budget would be exceeded; use another backend."""


class RateLimited(LLMError):
    """Groq said to wait longer than we are willing to."""


@dataclass
class ChatResult:
    text: str
    model: str
    backend: str
    usage: dict = field(default_factory=dict)
    finish_reason: str | None = None


def env_key(name: str) -> str:
    """Read a secret from the environment or from <project>/.env."""
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def clean_text(text: str) -> str:
    return THINK_RE.sub("", text or "").strip()


def estimate_tokens(messages: list[dict]) -> int:
    """Rough count: ~3 characters per token for mixed Hinglish/Devanagari/JSON text."""
    return sum(len(m.get("content") or "") for m in messages) // 3 + 50


# --------------------------------------------------------------------------- usage ledger
class UsageLedger:
    def __init__(self, path: Path = USAGE_PATH):
        self.path = path

    @staticmethod
    def today() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def _load(self) -> dict:
        if self.path.is_file():
            try:
                return json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                log.warning("  %s is not valid JSON; starting a fresh usage count.", self.path.name)
        return {}

    def used(self) -> dict:
        return self._load().get(self.today(), {"tokens": 0, "requests": 0})

    def add(self, model: str, tokens: int) -> dict:
        data = self._load()
        day = data.setdefault(self.today(), {"tokens": 0, "requests": 0, "models": {}})
        day["tokens"] += int(tokens)
        day["requests"] += 1
        day.setdefault("models", {})
        day["models"][model] = day["models"].get(model, 0) + int(tokens)
        # keep the last 30 days only
        for old in sorted(data)[:-30]:
            del data[old]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return day


# --------------------------------------------------------------------------- Groq
class GroqClient:
    backend = "groq"

    def __init__(self, cfg: dict | None = None, ledger: UsageLedger | None = None):
        self.cfg = {**GROQ_DEFAULTS, **(cfg or {})}
        self.ledger = ledger or UsageLedger()
        self.key = env_key("GROQ_API_KEY")
        self.model = self.cfg["model"]
        self._send_reasoning = bool(self.cfg.get("reasoning_effort"))
        self.disabled_reason = ""   # set on a daily limit or a refused key, so the rest of the run stays local
        self._minute_left: int | None = None      # tokens left in the current minute (from the last response)
        self._minute_reset_at = 0.0               # time.monotonic() when that per-minute window resets

    def available(self, messages: list[dict] | None = None) -> tuple[bool, str]:
        if self.disabled_reason:
            return False, self.disabled_reason
        if not self.key:
            return False, "GROQ_API_KEY is not set (add it to .env)"
        used = self.ledger.used()
        need = (estimate_tokens(messages) if messages else 5000) + int(self.cfg["max_tokens"])
        if used["tokens"] + need > int(self.cfg["daily_token_budget"]):
            return False, (f"today's Groq budget would be exceeded ({used['tokens']:,} of "
                           f"{int(self.cfg['daily_token_budget']):,} tokens used, this call needs up to {need:,})")
        if used["requests"] + 1 > int(self.cfg["daily_request_budget"]):
            return False, f"today's Groq request budget is used up ({used['requests']} requests)"
        return True, ""

    def _body(self, messages: list[dict], json_mode: bool, max_tokens: int | None = None) -> dict:
        body = {
            "model": self.model,
            "messages": messages,
            "temperature": float(self.cfg["temperature"]),
            "max_completion_tokens": int(max_tokens or self.cfg["max_tokens"]),
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        if self._send_reasoning:
            body["reasoning_effort"] = str(self.cfg["reasoning_effort"])
        return body

    def _wait_for_minute_window(self, messages: list[dict], max_tokens: int | None = None) -> None:
        """Groq also limits tokens per minute. If the last response said this call won't fit, wait for the reset."""
        if self._minute_left is None:
            return
        need = estimate_tokens(messages) + min(int(max_tokens or self.cfg["max_tokens"]), 3000)
        wait = self._minute_reset_at - time.monotonic()
        if self._minute_left < need and wait > 0:
            wait = min(wait + 1, float(self.cfg["max_wait_seconds"]))
            log.info("  Groq per-minute limit: waiting %.0fs before the next request ...", wait)
            time.sleep(wait)
            self._minute_left = None

    def chat(self, messages: list[dict], json_mode: bool = True, max_tokens: int | None = None) -> ChatResult:
        ok, why = self.available(messages)
        if not ok:
            raise BudgetExceeded(why)
        self._wait_for_minute_window(messages, max_tokens)
        attempts = 0
        while True:
            attempts += 1
            req = urllib.request.Request(
                GROQ_URL,
                data=json.dumps(self._body(messages, json_mode, max_tokens)).encode("utf-8"),
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                         "User-Agent": "video-pipeline/1.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=float(self.cfg["timeout"])) as r:
                    data = json.loads(r.read().decode("utf-8"))
                    remaining = r.headers.get("x-ratelimit-remaining-tokens")
                    reset = parse_reset(r.headers.get("x-ratelimit-reset-tokens"))
                    if remaining and remaining.isdigit():
                        self._minute_left = int(remaining)
                        self._minute_reset_at = time.monotonic() + (reset if reset is not None else 60)
                break
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "replace")[:600]
                if e.code == 429:
                    # The message says when to retry more precisely than the retry-after header:
                    # "... (TPM): Limit 8000, Used 6200, Requested 2400. Please try again in 4.5s."
                    m = TRY_AGAIN_RE.search(detail)
                    wait = (parse_reset(m.group(1)) if m else None) or parse_reset(e.headers.get("retry-after")) or 60.0
                    daily = "per day" in detail.lower() or "(tpd)" in detail.lower() or "(rpd)" in detail.lower()
                    if daily:
                        self.disabled_reason = "Groq daily limit reached"   # the rest of the run stays local
                        raise RateLimited(self.disabled_reason)
                    sizes = LIMIT_RE.search(detail)
                    if sizes and int(sizes.group(3)) > int(sizes.group(1)):
                        # waiting can never help; a smaller request (lower max_tokens) still can
                        raise RateLimited(f"Groq per-minute limit is {sizes.group(1)} tokens but this request "
                                          f"needs {sizes.group(3)} (lower groq.max_tokens in config.yaml)")
                    if wait <= float(self.cfg["max_wait_seconds"]) and attempts <= 4:
                        log.info("  Groq per-minute limit: waiting %.0fs ...%s", wait + 1,
                                 f" ({sizes.group(0)})" if sizes and attempts == 1 else "")
                        time.sleep(wait + 1)
                        continue
                    # a per-minute limit passes: don't switch Groq off for the rest of the run
                    raise RateLimited(f"Groq rate limit (retry after {wait:.0f}s)")
                if e.code == 400 and self._send_reasoning and "reasoning" in detail.lower():
                    log.info("  Groq model does not take reasoning_effort; retrying without it.")
                    self._send_reasoning = False
                    continue
                if e.code >= 500 and attempts <= 3:
                    time.sleep(2 * attempts)
                    continue
                if e.code in (401, 403):
                    self.disabled_reason = f"Groq refused the API key (HTTP {e.code})"
                raise LLMError(f"Groq HTTP {e.code}: {detail}")
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                if attempts <= 2:
                    time.sleep(2 * attempts)
                    continue
                raise LLMError(f"Groq unreachable: {e}")

        usage = data.get("usage") or {}
        tokens = int(usage.get("total_tokens") or 0)
        day = self.ledger.add(self.model, tokens)
        log.info("  Groq: %s tokens (today %s / %s%s)", f"{tokens:,}", f"{day['tokens']:,}",
                 f"{int(self.cfg['daily_token_budget']):,}",
                 f", server says {int(remaining):,} tokens left this minute" if remaining and remaining.isdigit() else "")
        choice = data["choices"][0]
        text = clean_text(choice["message"].get("content") or "")
        if not text:
            raise LLMError(f"Groq returned no text (finish_reason={choice.get('finish_reason')})")
        return ChatResult(text, self.model, self.backend, usage, choice.get("finish_reason"))


# --------------------------------------------------------------------------- local llama.cpp
class LocalClient:
    """Wraps scriptgen.LlamaServer. With thinking off (default for the planner) JSON is enforced
    by llama.cpp's grammar; with thinking on it is only requested in the prompt."""
    backend = "local"

    def __init__(self, server, thinking: bool = False, max_tokens: int | None = None):
        self.server = server
        self.model = Path(server.llm["model"]).name
        self.extra: dict = {}
        if not thinking:   # Qwen3-style templates: answer directly; thinking can fill the whole context
            self.extra["chat_template_kwargs"] = {"enable_thinking": False}
        if max_tokens:
            self.extra["max_tokens"] = int(max_tokens)

    def available(self, messages: list[dict] | None = None) -> tuple[bool, str]:
        return True, ""

    def chat(self, messages: list[dict], json_mode: bool = True, max_tokens: int | None = None) -> ChatResult:
        extra = dict(self.extra)
        if max_tokens:
            extra["max_tokens"] = int(max_tokens)
        if json_mode and "chat_template_kwargs" in extra:
            # thinking is off, so a JSON grammar can't block it: output is always well-formed JSON
            extra["response_format"] = {"type": "json_object"}
        try:
            data = self.server.complete(messages, **extra)
        except Exception as e:  # noqa: BLE001 - report any server problem the same way
            raise LLMError(f"local model failed: {e}")
        choice = data["choices"][0]
        text = clean_text(choice["message"].get("content") or "")
        if not text:
            raise LLMError(f"local model returned no text (finish_reason={choice.get('finish_reason')})")
        return ChatResult(text, self.model, self.backend, data.get("usage") or {}, choice.get("finish_reason"))


# --------------------------------------------------------------------------- JSON helpers
FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def parse_json(text: str) -> dict:
    """Parse a JSON object from model output, tolerating code fences and text around it."""
    s = FENCE_RE.sub("", text.strip())
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found in the model output")
    return json.loads(s[start:end + 1])
