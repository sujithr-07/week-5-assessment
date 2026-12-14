from __future__ import annotations

import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.config import Settings, get_settings
from app.deps import get_llm
from app.models import ChatRequest
from app.security import require_api_key
from app.tokens import count_tokens

router = APIRouter(tags=["chat"])


def sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


@router.post("/chat/stream", dependencies=[Depends(require_api_key)])
async def chat_stream(
    body: ChatRequest,
    settings: Settings = Depends(get_settings),
    llm=Depends(get_llm),
) -> StreamingResponse:
    messages: list[dict] = []
    if body.system:
        messages.append({"role": "system", "content": body.system})
    messages.append({"role": "user", "content": body.prompt})

    used = count_tokens(messages)
    if used > settings.max_request_tokens:
        raise HTTPException(
            status_code=413,
            detail=f"Request uses {used} tokens, limit is {settings.max_request_tokens}",
        )

    async def event_stream() -> AsyncIterator[str]:
        yield sse({"type": "start", "model": llm.model, "prompt_tokens": used})
        try:
            async for delta in llm.stream(messages):
                yield sse({"type": "delta", "text": delta})
        except Exception as exc:  # noqa: BLE001 - surfaced to the client
            yield sse({"type": "error", "message": f"{type(exc).__name__}: {exc}"})
        finally:
            yield sse({"type": "done"})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )