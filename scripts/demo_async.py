"""Task 2 demo: 10 questions sequential vs parallel(3)."""
import asyncio

from app.llm.async_runner import run_parallel, run_sequential
from app.llm.groq_provider import GroqProvider

QUESTIONS = [f"Give me one short fact about the number {i}." for i in range(1, 11)]


async def main() -> None:
    provider = GroqProvider()

    async def call(question: str):
        return await provider.chat([{"role": "user", "content": question}])

    seq, seq_s = await run_sequential(QUESTIONS, call)
    print(f"Sequential {seq_s:.1f} s")

    par, par_s = await run_parallel(QUESTIONS, call, limit=3)
    print(f"Parallel (limit 3) {par_s:.1f} s")

    ok = sum(1 for r in par if not isinstance(r, Exception))
    print(f"parallel succeeded: {ok}/{len(par)}")


if __name__ == "__main__":
    asyncio.run(main())