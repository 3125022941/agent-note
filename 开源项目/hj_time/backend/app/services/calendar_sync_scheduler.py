"""Background scheduler for saved ICS calendar sources."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from sqlmodel import Session

from app.db import engine
from app.repositories import calendar_source_repo
from app.services import calendar_sync_service

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _scan_and_sync() -> None:
    """Sync enabled sources that are due."""
    now = datetime.now(timezone.utc)
    try:
        with Session(engine) as session:
            sources = calendar_source_repo.list_due_sources(session, now)
            if not sources:
                return
            logger.info("calendar sync scan: %d source(s) due", len(sources))
            for source in sources:
                try:
                    result = calendar_sync_service.sync_source(session, source)
                    logger.info(
                        "calendar source synced id=%s status=%s added=%s updated=%s removed=%s",
                        source.id,
                        result.status,
                        result.added,
                        result.updated,
                        result.removed,
                    )
                except Exception as e:  # noqa: BLE001
                    logger.exception("calendar source sync failed id=%s: %s", source.id, e)
    except Exception as e:  # noqa: BLE001
        logger.exception("calendar sync scan failed: %s", e)


def start_scheduler() -> BackgroundScheduler:
    """Start background calendar sync scheduler."""
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _scan_and_sync,
        trigger="interval",
        minutes=1,
        id="calendar_source_sync",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("calendar sync scheduler started")
    return _scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("calendar sync scheduler stopped")
