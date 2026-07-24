"""定时提醒调度器。

用 APScheduler BackgroundScheduler 每分钟扫描一次 items：
- scheduled_at 在"未来 15 分钟内"
- reminded_at 为空（未提醒过）
- status = open

命中则调 feishu_app_notifier.send_reminder，并标记 reminded_at。
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from sqlmodel import Session, select

from app.db import engine
from app.models import Item, ItemStatus
from app.services import feishu_app_notifier

logger = logging.getLogger(__name__)


def _send_reminder(session: Session, item_title: str, scheduled_at: str) -> bool:
    """只用应用机器人（发个人），不回退群 webhook。"""
    if not feishu_app_notifier.is_configured(session):
        logger.info("feishu app notifier not configured, skip reminder")
        return False
    ok = feishu_app_notifier.send_reminder(session, item_title, scheduled_at)
    if not ok:
        logger.warning("feishu app notifier failed, reminder skipped")
    return ok

# 提前提醒窗口（分钟）
REMIND_AHEAD_MINUTES = 15

_scheduler: BackgroundScheduler | None = None


def _scan_and_remind() -> None:
    """扫描待提醒项并发飞书推送。"""
    now = datetime.now(timezone.utc)
    window_end = now + timedelta(minutes=REMIND_AHEAD_MINUTES)
    try:
        with Session(engine) as session:
            stmt = select(Item).where(
                Item.status == ItemStatus.open.value,
                Item.scheduled_at.is_not(None),  # type: ignore[union-attr]
                Item.scheduled_at <= window_end,
                Item.scheduled_at >= now,
                Item.reminded_at.is_(None),  # type: ignore[union-attr]
            )
            items = list(session.exec(stmt).all())
            if not items:
                return
            logger.info("reminder scan: %d item(s) due", len(items))
            for item in items:
                ok = _send_reminder(session, item.title, item.scheduled_at.isoformat())
                # 无论推送成功与否都标记，避免失败重试刷屏；失败靠日志
                item.reminded_at = now
                session.add(item)
                logger.info("reminder sent item=%s ok=%s", item.id, ok)
            session.commit()
    except Exception as e:  # noqa: BLE001
        logger.exception("reminder scan failed: %s", e)


def start_scheduler() -> BackgroundScheduler:
    """启动后台调度器（idempotent）。"""
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _scan_and_remind,
        trigger="interval",
        minutes=1,
        id="reminder_scan",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("reminder scheduler started")
    return _scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("reminder scheduler stopped")
