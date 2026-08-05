"""FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from sqlmodel import Session

from app.config import get_settings
from app.db import backfill_completed_at, get_session, init_db
from app.repositories import item_repo
from app.routes import calendar_import, chat, config, conversations, farm, items, stats
from app.services import calendar_sync_scheduler, proactive_scheduler, reminder_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    backfill_completed_at()
    proactive_scheduler.init_default_config()
    reminder_scheduler.start_scheduler()
    calendar_sync_scheduler.start_scheduler()
    proactive_scheduler.start_scheduler()
    yield
    proactive_scheduler.shutdown_scheduler()
    calendar_sync_scheduler.shutdown_scheduler()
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
    app.include_router(stats.router)

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/preview", tags=["meta"], response_class=HTMLResponse)
    @app.get("/", tags=["meta"], response_class=HTMLResponse, include_in_schema=False)
    def preview() -> HTMLResponse:
        """联通预览页：模拟 Flutter UI，调用 REST + SSE。"""
        html_path = Path(__file__).parent / "preview.html"
        return HTMLResponse(
            html_path.read_text(encoding="utf-8"),
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )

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

    @app.post("/debug/feishu-test", tags=["meta"])
    def debug_feishu_test(session: Session = Depends(get_session)) -> dict:
        """联调用：检查飞书 notifier 配置并发一条测试消息。"""
        from app.services import feishu_app_notifier, feishu_notifier
        app_configured = feishu_app_notifier.is_configured(session)
        webhook_configured = bool(feishu_notifier._resolve_webhook(session))
        msg = f"🔔 联调测试 @ {__import__('datetime').datetime.now().isoformat()}"
        app_ok = feishu_app_notifier.send(session, "飞书应用机器人联调", msg) if app_configured else False
        webhook_ok = feishu_notifier.send(session, "飞书群机器人联调", msg) if webhook_configured else False
        return {
            "app_notifier": {"configured": app_configured, "sent": app_ok},
            "webhook": {"configured": webhook_configured, "sent": webhook_ok},
        }

    @app.post("/debug/proactive/{kind}", tags=["meta"])
    def debug_proactive(kind: str) -> dict:
        """联调用：手动触发主动消息（morning/pre_task/idle/evening）。"""
        kind_map = {
            "morning": proactive_scheduler.run_morning_briefing,
            "noon": proactive_scheduler.run_noon_briefing,
            "pre_task": proactive_scheduler.run_pre_task_reminder,
            "idle": proactive_scheduler.run_idle_nudge,
            "evening": proactive_scheduler.run_evening_review,
        }
        fn = kind_map.get(kind)
        if fn is None:
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail=f"unknown kind: {kind}")
        fn()
        return {"status": "triggered", "kind": kind}

    return app


app = create_app()
