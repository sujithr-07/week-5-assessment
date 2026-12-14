from __future__ import annotations

from typing import Any, Iterable

import tiktoken

_ENCODING = None
PER_MESSAGE_OVERHEAD = 4  

def _enc():
    global _ENCODING
    if _ENCODING is None:
        _ENCODING = tiktoken.get_encoding("o200k_base")
    return _ENCODING


def count_text(text: str) -> int:
    if not text:
        return 0
    return len(_enc().encode(text))


def _content_to_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, dict):
                parts.append(str(part.get("text") or part.get("content") or ""))
            else:
                parts.append(str(part))
        return " ".join(parts)
    return str(content)


def count_tokens(messages: Iterable[dict | str]) -> int:
    """Count tokens for a list of chat messages or raw strings."""
    total = 0
    for msg in messages:
        if isinstance(msg, str):
            total += count_text(msg)
            continue
        total += PER_MESSAGE_OVERHEAD
        total += count_text(str(msg.get("role", "")))
        total += count_text(_content_to_text(msg.get("content")))
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {})
            total += count_text(str(fn.get("name", "")))
            total += count_text(str(fn.get("arguments", "")))
    return total


def over_budget(messages: Iterable[dict | str], limit: int) -> bool:
    return count_tokens(messages) > limit