"""FastAPI application factory."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_admin, routes_sessions, routes_stream
from app.config import Settings, get_settings
from app.errors import register_error_handlers


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(title="LLM Chat Backbone", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list[:2],  # exactly 2 origins
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    register_error_handlers(app)

    app.include_router(routes_admin.router)      # /health (public), /usage
    app.include_router(routes_stream.router)     # /chat/stream
    app.include_router(routes_sessions.router)   # /sessions/*
    return app


app = create_app()