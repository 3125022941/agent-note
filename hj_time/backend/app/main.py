"""FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.config import get_settings
from app.db import init_db
from app.routes import chat, config, conversations, farm, items
from app.services import reminder_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler = reminder_scheduler.start_scheduler()
    yield
    reminder_scheduler.shutdown_scheduler()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Claudian Planner Backend",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.cors_origin == "*" else [settings.cors_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(items.router)
    app.include_router(farm.router)
    app.include_router(config.router)
    app.include_router(conversations.router)
    app.include_router(chat.router)

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/preview", tags=["meta"], response_class=HTMLResponse)
    @app.get("/", tags=["meta"], response_class=HTMLResponse, include_in_schema=False)
    def preview() -> HTMLResponse:
        """联通预览页：模拟 Flutter UI，调用 REST + SSE。"""
        html_path = Path(__file__).parent / "preview.html"
        return HTMLResponse(html_path.read_text(encoding="utf-8"))

    return app


app = create_app()
