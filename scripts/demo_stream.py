"""Task 1: compare time-to-first-token, streaming vs non-streaming."""
import asyncio
import time

from app.llm.groq_provider import GroqProvider

PROMPT = "Write exactly 80 words about why the ocean is blue."


async def main() -> None:
    provider = GroqProvider()
    messages = [{"role": "user", "content": PROMPT}]

    t0 = time.perf_counter()
    _ = await provider.chat(messages)
    print(f"Non-streaming: first output after {time.perf_counter() - t0:.2f} s")

    t0 = time.perf_counter()
    ttft = None
    chunks: list[str] = []
    async for delta in provider.stream(messages):
        if ttft is None:
            ttft = time.perf_counter() - t0
        chunks.append(delta)
    print(f"Streaming:     first token after {ttft:.2f} s  ({len(chunks)} chunks)")


if __name__ == "__main__":
    asyncio.run(main())