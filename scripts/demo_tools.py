"""Task 3 demo: 3 tool calls in one round + error recovery."""
import asyncio
import json

from app.llm.groq_provider import GroqProvider
from app.tools.loop import run_tool_loop


async def main() -> None:
    provider = GroqProvider()
    messages = [
        {"role": "system", "content": "You are a support agent. Use tools, never guess."},
        {
            "role": "user",
            "content": (
                "I'm Ada, customer C1. What's the status of order A1001, and "
                "order 9999? Also what would a gold-tier discount be on $200?"
            ),
        },
    ]
    result = await run_tool_loop(messages, provider.chat)
    print(f"Tool calls in one round: {len(result.transcript)}")
    for item in result.transcript:
        print(f"  {item['tool_call_id']} {item['name']} -> {json.dumps(item['result'])}")
    print("\nFinal answer:\n", result.final.text if result.final else result.error)


if __name__ == "__main__":
    asyncio.run(main())