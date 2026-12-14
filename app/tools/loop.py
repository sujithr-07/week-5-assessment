"""One reusable tool loop, max 5 rounds, parallel within a round."""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from app.llm.base import LLMResponse
from app.tools.registry import execute_tool
from app.tools.schemas import TOOL_SCHEMAS

MAX_ROUNDS = 5

LLMCallable = Callable[..., Awaitable[LLMResponse]]


@dataclass
class ToolLoopResult:
    rounds: int
    final: LLMResponse | None
    messages: list[dict]
    transcript: list[dict] = field(default_factory=list)
    error: str | None = None


async def run_tool_loop(
    messages: list[dict],
    llm: LLMCallable,
    *,
    tools: list[dict] | None = TOOL_SCHEMAS,
    max_rounds: int = MAX_ROUNDS,
    executor: Callable[[str, Any], dict] = execute_tool,
) -> ToolLoopResult:
    transcript: list[dict] = []

    for round_no in range(1, max_rounds + 1):
        response = await llm(messages, tools=tools)
        messages.append(response.as_assistant_message())

        if not response.tool_calls:
            return ToolLoopResult(
                rounds=round_no, final=response, messages=messages,
                transcript=transcript,
            )

        # Execute every tool call of this round in parallel.
        results = await asyncio.gather(
            *[
                asyncio.to_thread(
                    executor,
                    call["function"]["name"],
                    call["function"]["arguments"],
                )
                for call in response.tool_calls
            ]
        )

        for call, result in zip(response.tool_calls, results):
            name = call["function"]["name"]
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "name": name,
                    "content": json.dumps(result),
                }
            )
            transcript.append(
                {"tool_call_id": call["id"], "name": name, "result": result}
            )

    return ToolLoopResult(
        rounds=max_rounds, final=None, messages=messages,
        transcript=transcript, error="max_rounds_exceeded",
    )