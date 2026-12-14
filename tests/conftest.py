from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.deps import get_llm, get_store
from app.llm.base import LLMResponse
from app.main import create_app
from app.store import InMemoryStore


class FakeLLM:
    model = "fake-model"

    def __init__(self) -> None:
        self.calls: list[list[dict]] = []
        self.fail = False

    async def chat(self, messages, *, temperature=0.2, tools=None):
        self.calls.append(messages)
        if self.fail:
            raise RuntimeError("provider exploded")
        return LLMResponse(
            text="Hello from fake",
            model=self.model,
            provider="fake",
            prompt_tokens=10,
            completion_tokens=5,
        )

    async def stream(self, messages, *, temperature=0.2):
        self.calls.append(messages)
        if self.fail:
            raise RuntimeError("provider exploded")
        for part in ["Hello", " from", " fake"]:
            yield part


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def settings(tmp_path, monkeypatch):
    import app.usage as usage_module

    monkeypatch.setattr(usage_module, "LOG_PATH", tmp_path / "usage.jsonl")
    return Settings(
        _env_file=None,
        api_keys="test-key",
        cors_origins="http://a.test,http://b.test",
        max_request_tokens=8000,
    )


@pytest.fixture
def client(settings, fake_llm):
    application = create_app(settings)
    store = InMemoryStore()
    application.dependency_overrides[get_settings] = lambda: settings
    application.dependency_overrides[get_llm] = lambda: fake_llm
    application.dependency_overrides[get_store] = lambda: store
    with TestClient(application) as test_client:
        test_client.store = store  # type: ignore[attr-defined]
        yield test_client
    application.dependency_overrides.clear()


@pytest.fixture
def auth() -> dict:
    return {"x-api-key": "test-key"}