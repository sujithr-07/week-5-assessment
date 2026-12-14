from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_admin, routes_stream
from app.config import Settings, get_settings

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful, concise company support assistant. "
    "Never invent order ids or customer data."
)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(title="LLM Chat Backbone", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list[:2],  # limited to 2 origins
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    app.include_router(routes_admin.router)
    app.include_router(routes_stream.router)
    # routes_sessions is wired in Commit 8
    return app


app = create_app()