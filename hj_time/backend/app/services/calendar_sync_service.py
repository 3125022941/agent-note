"""Sync saved ICS calendar sources into read-only planner items."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.models import CalendarSource, Item, ItemSource, ItemStatus, ItemType
from app.schemas.api import CalendarSyncResult
from app.services.calendar_import_service import fetch_ics, parse_ics


def _sync_window(source: CalendarSource, now: datetime) -> tuple[datetime, datetime]:
    return (
        now - timedelta(days=source.days_back),
        now + timedelta(days=source.days_ahead),
    )


def _as_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _mark_source_success(source: CalendarSource, now: datetime) -> None:
    source.last_synced_at = now
    source.last_sync_status = "success"
    source.last_sync_error = None
    source.updated_at = now


def _mark_source_error(source: CalendarSource, now: datetime, message: str) -> None:
    source.last_synced_at = now
    source.last_sync_status = "error"
    source.last_sync_error = message[:500]
    source.updated_at = now


def sync_source(
    session: Session, source: CalendarSource, now: datetime | None = None
) -> CalendarSyncResult:
    """Fetch one ICS source and upsert its events into read-only calendar items."""
    now = now or datetime.now(timezone.utc)
    date_from, date_to = _sync_window(source, now)
    try:
        ics_text = fetch_ics(source.ics_url)
        events = parse_ics(ics_text, date_from=date_from, date_to=date_to)
    except Exception as e:  # noqa: BLE001
        message = str(e)
        _mark_source_error(source, now, message)
        session.add(source)
        session.commit()
        return CalendarSyncResult(status="error", message=message)

    added = 0
    updated = 0
    skipped = 0
    seen_uids: set[str] = set()
    existing_items = {
        item.external_event_id: item
        for item in session.exec(
            select(Item).where(
                Item.source == ItemSource.external_calendar.value,
                Item.external_source_id == source.id,
                Item.external_event_id.is_not(None),  # type: ignore[union-attr]
            )
        ).all()
        if item.external_event_id
    }

    for event in events:
        if not event.uid:
            skipped += 1
            continue
        seen_uids.add(event.uid)
        item = existing_items.get(event.uid)
        if item is None:
            item = Item(
                type=ItemType.calendar.value,
                title=event.title,
                scheduled_at=event.start,
                duration_minutes=event.duration_minutes,
                time_zone=str(event.start.tzinfo) if event.start.tzinfo else None,
                status=ItemStatus.open.value,
                source=ItemSource.external_calendar.value,
                external_source_id=source.id,
                external_event_id=event.uid,
                is_read_only=True,
                last_imported_at=now,
            )
            session.add(item)
            added += 1
            continue

        item.title = event.title
        item.scheduled_at = event.start
        item.duration_minutes = event.duration_minutes
        item.time_zone = str(event.start.tzinfo) if event.start.tzinfo else None
        item.is_read_only = True
        item.last_imported_at = now
        item.external_removed_at = None
        item.updated_at = now
        session.add(item)
        updated += 1

    removed = 0
    for uid, item in existing_items.items():
        if uid in seen_uids or item.external_removed_at is not None:
            continue
        if item.scheduled_at:
            scheduled_at = _as_aware_utc(item.scheduled_at)
            if scheduled_at < date_from or scheduled_at > date_to:
                continue
        item.external_removed_at = now
        item.updated_at = now
        session.add(item)
        removed += 1

    _mark_source_success(source, now)
    session.add(source)
    session.commit()
    return CalendarSyncResult(
        status="success",
        added=added,
        updated=updated,
        removed=removed,
        skipped=skipped,
        total_parsed=len(events),
    )
