"""Calendar import REST 端点：直接导入 ICS 文本或 URL。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import Item, ItemSource, ItemType
from app.repositories import calendar_source_repo
from app.repositories import item_repo
from app.schemas.api import (
    CalendarSourceCreate,
    CalendarSourceOut,
    CalendarSourceUpdate,
    CalendarSyncResult,
    ItemCreate,
)
from app.services import calendar_sync_service
from app.services.calendar_import_service import parse_ics, fetch_ics

router = APIRouter(prefix="/calendar", tags=["calendar"])


class ImportRequest(BaseModel):
    ics_url: str | None = None
    ics_text: str | None = None
    days_ahead: int = 30
    days_back: int = 7


@router.post("/sources", response_model=CalendarSourceOut)
def create_calendar_source(
    req: CalendarSourceCreate, session: Session = Depends(get_session)
) -> CalendarSourceOut:
    source = calendar_source_repo.create_source(session, req)
    return CalendarSourceOut.model_validate(source)


@router.get("/sources", response_model=list[CalendarSourceOut])
def list_calendar_sources(session: Session = Depends(get_session)) -> list[CalendarSourceOut]:
    return [
        CalendarSourceOut.model_validate(source)
        for source in calendar_source_repo.list_sources(session)
    ]


@router.patch("/sources/{source_id}", response_model=CalendarSourceOut)
def update_calendar_source(
    source_id: str,
    req: CalendarSourceUpdate,
    session: Session = Depends(get_session),
) -> CalendarSourceOut:
    source = calendar_source_repo.update_source(session, source_id, req)
    if source is None:
        raise HTTPException(status_code=404, detail="Calendar source not found")
    return CalendarSourceOut.model_validate(source)


@router.delete("/sources/{source_id}", response_model=CalendarSourceOut)
def delete_calendar_source(
    source_id: str, session: Session = Depends(get_session)
) -> CalendarSourceOut:
    source = calendar_source_repo.disable_source(session, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Calendar source not found")
    return CalendarSourceOut.model_validate(source)


@router.post("/sources/{source_id}/sync", response_model=CalendarSyncResult)
def sync_calendar_source(
    source_id: str, session: Session = Depends(get_session)
) -> CalendarSyncResult:
    source = calendar_source_repo.get_source(session, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Calendar source not found")
    return calendar_sync_service.sync_source(session, source)


@router.post("/import")
def import_calendar(req: ImportRequest, session: Session = Depends(get_session)) -> dict:
    """导入 ICS 日历事件为只读计划项。"""
    if not req.ics_url and not req.ics_text:
        return {"status": "error", "message": "需要提供 ics_url 或 ics_text"}

    now = datetime.now(timezone.utc)
    date_from = now - timedelta(days=req.days_back)
    date_to = now + timedelta(days=req.days_ahead)

    try:
        text = req.ics_text if req.ics_text else fetch_ics(req.ics_url)
    except Exception as e:  # noqa: BLE001
        return {"status": "error", "message": f"获取 ICS 失败: {e}"}

    try:
        events = parse_ics(text, date_from=date_from, date_to=date_to)
    except Exception as e:  # noqa: BLE001
        return {"status": "error", "message": f"解析 ICS 失败: {e}"}

    existing_ext_ids = {
        ext_id for ext_id in session.exec(select(Item.external_event_id)).all() if ext_id
    }

    added = 0
    skipped = 0
    imported_items = []
    for ev in events:
        if ev.uid and ev.uid in existing_ext_ids:
            skipped += 1
            continue
        req_item = ItemCreate(
            type=ItemType.calendar,
            title=ev.title,
            scheduled_at=ev.start,
            duration_minutes=ev.duration_minutes,
            time_zone=str(ev.start.tzinfo) if ev.start.tzinfo else None,
            source=ItemSource.external_calendar,
            external_event_id=ev.uid,
            is_read_only=True,
        )
        item = item_repo.create_item(session, req_item)
        added += 1
        imported_items.append({"id": item.id, "title": item.title, "scheduled_at": item.scheduled_at.isoformat() if item.scheduled_at else None})

    return {
        "status": "imported",
        "added": added,
        "skipped": skipped,
        "total_parsed": len(events),
        "items": imported_items,
    }
