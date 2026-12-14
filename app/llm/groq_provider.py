from __future__ import annotations

import time
from typing import AsyncIterator

from openai import AsyncOpenAI

from app.config import Settings, get_settings
from app.llm.base import LLMResponse
from app.llm.retry import llm_retry
from app.usage import log_call


class GroqProvider:
    name = "groq"

    def __init__(self, settings: Settings | None = None, client: AsyncOpenAI | None = None):
        self.settings = settings or get_settings()
        self.model = self.settings.groq_model
        self._client = client or AsyncOpenAI(
            api_key=self.settings.groq_api_key,
            base_url=self.settings.groq_base_url,
        )

    @llm_retry
    async def _chat_once(self, messages: list[dict], temperature: float, tools: list[dict] | None):
        kwargs: dict = {"model": self.model, "messages": messages, "temperature": temperature}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        return await self._client.chat.completions.create(**kwargs)

    async def chat(
        self,
        messages: list[dict],
        *,
        temperature: float = 0.2,
        tools: list[dict] | None = None,
    ) -> LLMResponse:
        started = time.perf_counter()
        try:
            raw = await self._chat_once(messages, temperature, tools)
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

        choice = raw.choices[0]
        tool_calls = []
        for tc in (choice.message.tool_calls or []):
            tool_calls.append(
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
            )

        resp = LLMResponse(
            text=choice.message.content or "",
            model=raw.model,
            provider=self.name,
            prompt_tokens=raw.usage.prompt_tokens if raw.usage else 0,
            completion_tokens=raw.usage.completion_tokens if raw.usage else 0,
            tool_calls=tool_calls,
            finish_reason=choice.finish_reason,
        )
        log_call(
            provider=self.name,
            model=resp.model,
            prompt_tokens=resp.prompt_tokens,
            completion_tokens=resp.completion_tokens,
            latency_ms=(time.perf_counter() - started) * 1000,
        )
        return resp

    async def stream(
        self, messages: list[dict], *, temperature: float = 0.2
    ) -> AsyncIterator[str]:
        started = time.perf_counter()
        stream = await self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            stream=True,
            stream_options={"include_usage": True},
        )
        usage = None
        async for chunk in stream:
            if getattr(chunk, "usage", None):
                usage = chunk.usage
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content
        log_call(
            provider=self.name,
            model=self.model,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
            latency_ms=(time.perf_counter() - started) * 1000,
        )


_default_provider: GroqProvider | None = None


def _provider() -> GroqProvider:
    global _default_provider
    if _default_provider is None:
        _default_provider = GroqProvider()
    return _default_provider


async def ask_openai(prompt: str, system: str | None = None) -> LLMResponse:
    """Task 1 entry point: single-shot call, prints answer/model/usage."""
    messages: list[dict] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return await _provider().chat(messages)