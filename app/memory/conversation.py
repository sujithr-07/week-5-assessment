from __future__ import annotations

from typing import Callable

from app.tokens import count_text, count_tokens

SUMMARY_MAX_CHARS = 900


def extractive_summary(messages: list[dict]) -> str:
    """Deterministic fallback summariser that preserves early facts."""
    lines: list[str] = []
    for msg in messages:
        text = (msg.get("content") or "").strip().replace("\n", " ")
        if not text:
            continue
        lines.append(f"{msg.get('role', 'user')}: {text[:160]}")
    return "\n".join(lines)[:SUMMARY_MAX_CHARS]


class Conversation:
    def __init__(
        self,
        session_id: str,
        system_prompt: str,
        *,
        history_budget: int = 3000,
        system_budget: int = 500,
        output_budget: int = 1000,
        keep_last: int = 4,
        summarizer: Callable[[list[dict]], str] | None = None,
    ) -> None:
        self.session_id = session_id
        self.system_prompt = system_prompt
        self.history_budget = history_budget
        self.system_budget = system_budget
        self.output_budget = output_budget
        self.keep_last = keep_last
        self.summarizer = summarizer
        self.messages: list[dict] = []
        self._summary: str | None = None

    def add_user(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content})

    def add_assistant(self, content: str) -> None:
        self.messages.append({"role": "assistant", "content": content})

    def pop_last(self) -> None:
        if self.messages:
            self.messages.pop()

    def history_tokens(self) -> int:
        return count_tokens(self.messages)

    def total_tokens(self) -> int:
        return self.system_tokens() + self.history_tokens()

    def system_tokens(self) -> int:
        return count_text(self.system_prompt) + count_text(self._summary or "")

    def _system_content(self) -> str:
        if not self._summary:
            return self.system_prompt
        return (
            f"{self.system_prompt}\n\n"
            f"Summary of earlier conversation (facts are authoritative):\n{self._summary}"
        )

    def build_messages(self, *, summarise: bool = True) -> list[dict]:
        if summarise and self.history_tokens() > self.history_budget:
            self._compact()
        return [{"role": "system", "content": self._system_content()}, *self.messages]

    def _summarise(self, older: list[dict]) -> str:
        if self.summarizer is not None:
            return self.summarizer(older)
        return extractive_summary(older)

    def _compact(self) -> None:
        keep: list[dict] = []
        kept_tokens = 0
        budget = int(self.history_budget * 0.6)

        for msg in reversed(self.messages):
            cost = count_tokens([msg])
            if len(keep) >= self.keep_last and kept_tokens + cost > budget:
                break
            keep.insert(0, msg)
            kept_tokens += cost

        older = self.messages[: len(self.messages) - len(keep)]
        if not older:
            return

        summary = self._summarise(older)
        self._summary = (
            f"{self._summary}\n{summary}".strip() if self._summary else summary
        )
        self.messages = keep