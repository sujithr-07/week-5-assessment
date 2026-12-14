from __future__ import annotations

from fastapi import APIRouter, Depends

from app.security import require_api_key
from app.usage import today_usage

router = APIRouter(tags=["admin"])


@router.get("/health")
async def health() -> dict:
    """Public liveness probe — no API key required."""
    return {"status": "ok"}


@router.get("/usage", dependencies=[Depends(require_api_key)])
async def usage() -> dict:
    """Today's (UTC) total tokens and cost."""
    return today_usage()