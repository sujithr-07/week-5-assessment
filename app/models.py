from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    system: str | None = Field(default=None, max_length=2000)


class UsageOut(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class SessionCreateResponse(BaseModel):
    session_id: str


class SessionChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class SessionChatResponse(BaseModel):
    session_id: str
    reply: str
    model: str
    usage: UsageOut


class MessageOut(BaseModel):
    role: str
    content: str


class MessagesResponse(BaseModel):
    session_id: str
    messages: list[MessageOut]
    history_tokens: int