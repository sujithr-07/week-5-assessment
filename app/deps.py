from __future__ import annotations

from functools import lru_cache

from app.config import Settings, get_settings
from app.llm.groq_provider import GroqProvider
from app.store import InMemoryStore, store


@lru_cache(maxsize=1)
def _build_llm() -> GroqProvider:
    return GroqProvider(get_settings())


def get_llm() -> GroqProvider:
    return _build_llm()


def get_store() -> InMemoryStore:
    return store


__all__ = ["Settings", "get_settings", "get_llm", "get_store"]