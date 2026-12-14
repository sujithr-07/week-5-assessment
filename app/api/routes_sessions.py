from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings
from app.deps import get_llm, get_store
from app.memory.conversation import Conversation
from app.models import (
    MessageOut,
    MessagesResponse,
    SessionChatRequest,
    SessionChatResponse,
    SessionCreateResponse,
    UsageOut,
)
from app.security import require_api_key
from app.tokens import count_tokens

router = APIRouter(
    prefix="/sessions",
    tags=["sessions"],
    dependencies=[Depends(require_api_key)],
)

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful, concise company support assistant. "
    "Never invent order ids or customer data."
)


@router.post("", response_model=SessionCreateResponse, status_code=201)
async def create_session(
    settings: Settings = Depends(get_settings),
    store=Depends(get_store),
) -> SessionCreateResponse:
    session_id = uuid4().hex
    store.create(
        session_id,
        Conversation(
            session_id,
            DEFAULT_SYSTEM_PROMPT,
            history_budget=settings.history_budget,
            system_budget=settings.system_budget,
            output_budget=settings.output_budget,
        ),
    )
    return SessionCreateResponse(session_id=session_id)


@router.post("/{session_id}/chat", response_model=SessionChatResponse)
async def session_chat(
    session_id: str,
    body: SessionChatRequest,
    settings: Settings = Depends(get_settings),
    store=Depends(get_store),
    llm=Depends(get_llm),
) -> SessionChatResponse:
    conversation: Conversation | None = store.get(session_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Session not found")

    conversation.add_user(body.message)
    messages = conversation.build_messages()

    used = count_tokens(messages)
    if used > settings.max_request_tokens:
        conversation.pop_last()
        raise HTTPException(
            status_code=413,
            detail=f"Request uses {used} tokens, limit is {settings.max_request_tokens}",
        )

    try:
        response = await llm.chat(messages)
    except Exception as exc:  # noqa: BLE001
        conversation.pop_last()
        raise HTTPException(
            status_code=502, detail=f"LLM provider failure: {exc}"
        ) from exc

    conversation.add_assistant(response.text)

    return SessionChatResponse(
        session_id=session_id,
        reply=response.text,
        model=response.model,
        usage=UsageOut(
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            total_tokens=response.total_tokens,
        ),
    )


@router.get("/{session_id}/messages", response_model=MessagesResponse)
async def list_messages(
    session_id: str,
    store=Depends(get_store),
) -> MessagesResponse:
    conversation: Conversation | None = store.get(session_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Session not found")

    return MessagesResponse(
        session_id=session_id,
        messages=[
            MessageOut(role=m["role"], content=m.get("content") or "")
            for m in conversation.messages
        ],
        history_tokens=conversation.history_tokens(),
    )