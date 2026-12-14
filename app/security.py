from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.config import Settings, get_settings


async def require_api_key(
    x_api_key: Annotated[str | None, Header(alias="x-api-key")] = None,
    settings: Settings = Depends(get_settings),
) -> str:
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing x-api-key header",
        )
    for candidate in settings.api_key_set:
        if secrets.compare_digest(x_api_key, candidate):
            return x_api_key
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Invalid x-api-key",
    )