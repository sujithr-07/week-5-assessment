from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("llm.usage")

LOG_PATH = Path("logs/usage.jsonl")
_LOCK = threading.Lock()

# USD per 1_000_000 tokens -> (input, output). Edit to match current pricing.
PRICES: dict[str, tuple[float, float]] = {
    "openai/gpt-oss-120b": (0.15, 0.75),
    "openai/gpt-oss-20b": (0.075, 0.30),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gemini-2.0-flash-lite": (0.075, 0.30),
}
DEFAULT_PRICE = (0.0, 0.0)


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    p_in, p_out = PRICES.get(model, DEFAULT_PRICE)
    return round(
        prompt_tokens / 1_000_000 * p_in + completion_tokens / 1_000_000 * p_out, 8
    )


def log_call(
    *,
    provider: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    latency_ms: float | None = None,
    ok: bool = True,
    error: str | None = None,
    path: Path | None = None,
) -> dict:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "date": datetime.now(timezone.utc).date().isoformat(),
        "provider": provider,
        "model": model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
        "cost_usd": calculate_cost(model, prompt_tokens, completion_tokens),
        "latency_ms": round(latency_ms, 1) if latency_ms is not None else None,
        "ok": ok,
        "error": error,
    }
    target = Path(path) if path else LOG_PATH
    with _LOCK:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    return record


def today_usage(path: Path | None = None) -> dict:
    """Aggregate today's (UTC) tokens and cost from the JSONL log."""
    target = Path(path) if path else LOG_PATH
    today = datetime.now(timezone.utc).date().isoformat()
    totals = {
        "date": today,
        "requests": 0,
        "failed_requests": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "cost_usd": 0.0,
    }
    if not target.exists():
        return totals
    with target.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("date") != today:
                continue
            totals["requests"] += 1
            if not rec.get("ok", True):
                totals["failed_requests"] += 1
            totals["prompt_tokens"] += rec.get("prompt_tokens", 0)
            totals["completion_tokens"] += rec.get("completion_tokens", 0)
            totals["total_tokens"] += rec.get("total_tokens", 0)
            totals["cost_usd"] += rec.get("cost_usd", 0.0)
    totals["cost_usd"] = round(totals["cost_usd"], 8)
    return totals