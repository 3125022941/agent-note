"""Calendar source repository."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.models import CalendarSource
from app.schemas.api import CalendarSourceCreate, CalendarSourceUpdate


def create_source(session: Session, req: CalendarSourceCreate) -> CalendarSource:
    source = CalendarSource(
        name=req.name,
        ics_url=req.ics_url,
        enabled=req.enabled,
        sync_interval_minutes=req.sync_interval_minutes,
        days_back=req.days_back,
        days_ahead=req.days_ahead,
    )
    session.add(source)
    session.commit()
    session.refresh(source)
    return source


def list_sources(session: Session) -> list[CalendarSource]:
    stmt = select(CalendarSource).order_by(CalendarSource.created_at.asc())
    return list(session.exec(stmt).all())


def get_source(session: Session, source_id: str) -> CalendarSource | None:
    return session.get(CalendarSource, source_id)


def update_source(
    session: Session, source_id: str, req: CalendarSourceUpdate
) -> CalendarSource | None:
    source = session.get(CalendarSource, source_id)
    if source is None:
        return None
    changed = False
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(source, field, value)
        changed = True
    if changed:
        source.updated_at = datetime.now(timezone.utc)
        session.add(source)
        session.commit()
        session.refresh(source)
    return source


def disable_source(session: Session, source_id: str) -> CalendarSource | None:
    return update_source(session, source_id, CalendarSourceUpdate(enabled=False))


def _as_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def list_due_sources(session: Session, now: datetime | None = None) -> list[CalendarSource]:
    now = now or datetime.now(timezone.utc)
    enabled_sources = session.exec(
        select(CalendarSource).where(CalendarSource.enabled == True)  # noqa: E712
    ).all()
    due: list[CalendarSource] = []
    for source in enabled_sources:
        if source.last_synced_at is None:
            due.append(source)
            continue
        last_synced_at = _as_aware_utc(source.last_synced_at)
        next_sync = last_synced_at + timedelta(minutes=source.sync_interval_minutes)
        if next_sync <= now:
            due.append(source)
    return due
