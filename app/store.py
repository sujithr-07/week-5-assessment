from __future__ import annotations

import threading
from datetime import datetime, timezone

from app.memory.conversation import Conversation


class InMemoryStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Conversation] = {}
        self._lock = threading.Lock()

    def create(self, session_id: str, conversation: Conversation) -> Conversation:
        with self._lock:
            self._sessions[session_id] = conversation
        return conversation

    def get(self, session_id: str) -> Conversation | None:
        with self._lock:
            return self._sessions.get(session_id)

    def exists(self, session_id: str) -> bool:
        return self.get(session_id) is not None

    def delete(self, session_id: str) -> bool:
        with self._lock:
            return self._sessions.pop(session_id, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._sessions.clear()


store = InMemoryStore()