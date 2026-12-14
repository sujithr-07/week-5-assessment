import asyncio

from app.llm.gemini_provider import ask_claude
from app.llm.groq_provider import ask_openai


async def main() -> None:
    r1 = await ask_openai("In one sentence, what is exponential backoff?")
    print(f"[{r1.provider}/{r1.model}] {r1.text}")
    print(f"  usage: prompt={r1.prompt_tokens} completion={r1.completion_tokens} total={r1.total_tokens}\n")

    r2 = await ask_claude(
        "Name three benefits of streaming LLM responses.",
        system="You are a concise backend engineer. Answer in 3 bullets.",
    )
    print(f"[{r2.provider}/{r2.model}] {r2.text}")
    print(f"  usage: prompt={r2.prompt_tokens} completion={r2.completion_tokens} total={r2.total_tokens}")


if __name__ == "__main__":
    asyncio.run(main())