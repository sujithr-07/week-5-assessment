import pytest
from tenacity import wait_none

from app.llm.retry import build_retry


class FakeStatusError(Exception):
    def __init__(self, status_code: int):
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


async def test_retries_twice_then_succeeds(caplog):
    attempts: list[int] = []

    @build_retry(wait=wait_none())
    async def flaky():
        attempts.append(1)
        if len(attempts) < 3:
            raise FakeStatusError(429)
        return "ok"

    assert await flaky() == "ok"
    assert len(attempts) == 3


async def test_401_is_not_retried():
    attempts: list[int] = []

    @build_retry(wait=wait_none())
    async def unauthorised():
        attempts.append(1)
        raise FakeStatusError(401)

    with pytest.raises(FakeStatusError):
        await unauthorised()
    assert len(attempts) == 1


async def test_500_is_retried_up_to_five_attempts():
    attempts: list[int] = []

    @build_retry(wait=wait_none())
    async def always_500():
        attempts.append(1)
        raise FakeStatusError(503)

    with pytest.raises(FakeStatusError):
        await always_500()
    assert len(attempts) == 5