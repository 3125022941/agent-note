"""FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from sqlmodel import Session

from app.config import get_settings
from app.db import get_session, init_db
from app.repositories import item_repo
from app.routes import calendar_import, chat, config, conversations, farm, items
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
    app.include_router(chat.router)
    app.include_router(config.router)
    app.include_router(conversations.router)
    app.include_router(farm.router)
    app.include_router(items.router)
    app.include_router(calendar_import.router)

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/preview", tags=["meta"], response_class=HTMLResponse)
    @app.get("/", tags=["meta"], response_class=HTMLResponse, include_in_schema=False)
    def preview() -> HTMLResponse:
        """联通预览页：模拟 Flutter UI，调用 REST + SSE。"""
        html_path = Path(__file__).parent / "preview.html"
        return HTMLResponse(html_path.read_text(encoding="utf-8"))

    @app.get("/export", tags=["meta"])
    def export_snapshot(session: Session = Depends(get_session)) -> dict:
        """导出当前快照为 JSON（兼容 migrate_from_flutter.py 的输入格式）。"""
        from app.models import FarmState
        items = item_repo.list_items(session)
        farm = session.get(FarmState, 1)
        return {
            "items": [i.model_dump(mode="json") for i in items],
            "farm": farm.model_dump(mode="json") if farm else {"nutrients": 0, "growth_stage": 0, "is_visible": True},
        }

    return app


app = create_app()
