import asyncio
import logging

from tenacity import wait_none

from app.llm.retry import build_retry

logging.basicConfig(level=logging.WARNING, format="%(message)s")


class FakeHTTPError(Exception):
    def __init__(self, status_code: int):
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


async def show_429_then_success():
    """Attempt 1 failed (429) -> wait ... -> Attempt 3 succeeded."""
    attempts: list[int] = []

    @build_retry(wait=wait_none())
    async def flaky():
        attempts.append(1)
        if len(attempts) < 3:
            raise FakeHTTPError(429)
        return "ok"

    result = await flaky()
    print(f"\n429 case: attempts={len(attempts)} result={result}")


async def show_401_not_retried():
    attempts: list[int] = []

    @build_retry(wait=wait_none())
    async def unauthorised():
        attempts.append(1)
        raise FakeHTTPError(401)

    try:
        await unauthorised()
    except FakeHTTPError as exc:
        print(f"401 case: attempts={len(attempts)} error={exc}  (NOT retried)")


async def main():
    await show_429_then_success()
    await show_401_not_retried()


if __name__ == "__main__":
    asyncio.run(main())