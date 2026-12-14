"""Second provider via the official google-genai SDK.

Function name `ask_claude` is kept to match the task spec; swap the body for
the `anthropic` SDK if/when an Anthropic key is available.
"""
from __future__ import annotations

import time

from google import genai
from google.genai import types

from app.config import Settings, get_settings
from app.llm.base import LLMResponse
from app.llm.retry import llm_retry
from app.usage import log_call


class GeminiProvider:
    name = "gemini"

    def __init__(self, settings: Settings | None = None, client: genai.Client | None = None):
        self.settings = settings or get_settings()
        self.model = self.settings.gemini_model
        self._client = client or genai.Client(api_key=self.settings.gemini_api_key)

    @llm_retry
    async def _generate(self, prompt: str, system: str | None):
        config = types.GenerateContentConfig(
            system_instruction=system or None,
            temperature=0.2,
        )
        return await self._client.aio.models.generate_content(
            model=self.model, contents=prompt, config=config
        )

    async def chat(self, prompt: str, system: str | None = None) -> LLMResponse:
        started = time.perf_counter()
        try:
            raw = await self._generate(prompt, system)
        except Exception as exc:
            log_call(
                provider=self.name,
                model=self.model,
                prompt_tokens=0,
                completion_tokens=0,
                latency_ms=(time.perf_counter() - started) * 1000,
                ok=False,
                error=f"{type(exc).__name__}: {exc}",
            )
            raise

        meta = raw.usage_metadata
        resp = LLMResponse(
            text=raw.text or "",
            model=self.model,
            provider=self.name,
            prompt_tokens=getattr(meta, "prompt_token_count", 0) or 0,
            completion_tokens=getattr(meta, "candidates_token_count", 0) or 0,
        )
        log_call(
            provider=self.name,
            model=resp.model,
            prompt_tokens=resp.prompt_tokens,
            completion_tokens=resp.completion_tokens,
            latency_ms=(time.perf_counter() - started) * 1000,
        )
        return resp


_default_provider: GeminiProvider | None = None


def _provider() -> GeminiProvider:
    global _default_provider
    if _default_provider is None:
        _default_provider = GeminiProvider()
    return _default_provider


async def ask_claude(prompt: str, system: str | None = None) -> LLMResponse:
    """Task 1 entry point for the second provider."""
    return await _provider().chat(prompt, system=system)