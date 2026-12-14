"""Task 2: sequential vs parallel execution with a concurrency cap."""
from __future__ import annotations

import asyncio
import time
from typing import Any, Awaitable, Callable

from app.llm.base import LLMResponse


async def run_sequential(
    questions: list[str], call: Callable[[str], Awaitable[LLMResponse]]
) -> tuple[list[LLMResponse], float]:
    started = time.perf_counter()
    results = [await call(q) for q in questions]
    return results, time.perf_counter() - started


async def run_parallel(
    questions: list[str],
    call: Callable[[str], Awaitable[LLMResponse]],
    limit: int = 3,
) -> tuple[list[Any], float]:
    """Run with asyncio.gather under a Semaphore(limit).

    A failing call is captured as an exception object so the other tasks finish.
    """
    semaphore = asyncio.Semaphore(limit)
    started = time.perf_counter()

    async def guarded(question: str) -> Any:
        async with semaphore:
            try:
                return await call(question)
            except Exception as exc:  # noqa: BLE001 - isolated per task
                return exc

    results = await asyncio.gather(*(guarded(q) for q in questions))
    return list(results), time.perf_counter() - started