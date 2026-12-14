from __future__ import annotations

import json

from app import store
from app.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient


def test_health_is_public(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_missing_key_returns_401(client):
    assert client.post("/sessions").status_code == 401


def test_wrong_key_returns_403(client):
    response = client.post("/sessions", headers={"x-api-key": "wrong"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == 403


def test_create_session_and_chat(client, auth, fake_llm):
    created = client.post("/sessions", headers=auth)
    assert created.status_code == 201
    session_id = created.json()["session_id"]

    reply = client.post(
        f"/sessions/{session_id}/chat",
        headers=auth,
        json={"message": "Where is order A1001?"},
    )
    assert reply.status_code == 200
    payload = reply.json()
    assert payload["reply"] == "Hello from fake"
    assert payload["usage"]["total_tokens"] == 15
    assert len(fake_llm.calls) == 1


def test_empty_message_returns_422(client, auth):
    session_id = client.post("/sessions", headers=auth).json()["session_id"]
    response = client.post(
        f"/sessions/{session_id}/chat", headers=auth, json={"message": ""}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == 422


def test_message_over_2000_chars_returns_422(client, auth):
    session_id = client.post("/sessions", headers=auth).json()["session_id"]
    response = client.post(
        f"/sessions/{session_id}/chat", headers=auth, json={"message": "x" * 2001}
    )
    assert response.status_code == 422


def test_unknown_session_returns_404(client, auth):
    response = client.post(
        "/sessions/does-not-exist/chat", headers=auth, json={"message": "hi"}
    )
    assert response.status_code == 404


def test_llm_failure_returns_502(client, auth, fake_llm):
    session_id = client.post("/sessions", headers=auth).json()["session_id"]
    fake_llm.fail = True
    response = client.post(
        f"/sessions/{session_id}/chat", headers=auth, json={"message": "hi"}
    )
    assert response.status_code == 502


def test_messages_endpoint_returns_history(client, auth):
    session_id = client.post("/sessions", headers=auth).json()["session_id"]
    client.post(f"/sessions/{session_id}/chat", headers=auth, json={"message": "hi"})

    response = client.get(f"/sessions/{session_id}/messages", headers=auth)
    assert response.status_code == 200
    body = response.json()
    assert [m["role"] for m in body["messages"]] == ["user", "assistant"]


def test_stream_endpoint_emits_sse(client, auth):
    with client.stream(
        "POST",
        "/chat/stream",
        headers=auth,
        json={"prompt": "Say hello"},
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        body = "".join(response.iter_text())

    events = [
        json.loads(line[len("data: "):])
        for line in body.splitlines()
        if line.startswith("data: ")
    ]
    assert events[0]["type"] == "start"
    assert any(e["type"] == "delta" for e in events)
    assert events[-1]["type"] == "done"


def test_cors_limited_to_two_origins(client):
    allowed = client.options(
        "/health",
        headers={
            "Origin": "http://a.test",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.headers["access-control-allow-origin"] == "http://a.test"

    blocked = client.options(
        "/health",
        headers={
            "Origin": "http://evil.test",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in blocked.headers


def test_token_budget_returns_413(fake_llm):
    strict = Settings(
        _env_file=None,
        api_keys="test-key",
        cors_origins="http://a.test,http://b.test",
        max_request_tokens=5,
    )
    application = create_app(strict)
    application.dependency_overrides[Settings] = lambda: strict
    from app.config import get_settings
    from app.deps import get_llm, get_store
    from app.store import InMemoryStore

    store = InMemoryStore()

    application.dependency_overrides[get_settings] = lambda: strict
    application.dependency_overrides[get_llm] = lambda: fake_llm
    application.dependency_overrides[get_store] = lambda: store
    
    with TestClient(application) as test_client:
        session_id = test_client.post(
            "/sessions", headers={"x-api-key": "test-key"}
        ).json()["session_id"]
        response = test_client.post(
            f"/sessions/{session_id}/chat",
            headers={"x-api-key": "test-key"},
            json={"message": "this message is definitely longer than five tokens"},
        )
    assert response.status_code == 413