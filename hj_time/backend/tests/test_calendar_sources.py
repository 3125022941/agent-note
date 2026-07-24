"""Calendar source API and sync tests."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.models import CalendarSource


ICS_ONE = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:event-001@test
DTSTAMP:20260724T100000Z
DTSTART:20260725T100000Z
DTEND:20260725T110000Z
SUMMARY:项目评审
END:VEVENT
END:VCALENDAR
"""


ICS_UPDATED = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:event-001@test
DTSTAMP:20260724T100000Z
DTSTART:20260725T120000Z
DTEND:20260725T130000Z
SUMMARY:项目评审改期
END:VEVENT
END:VCALENDAR
"""


ICS_TWO = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:event-001@test
DTSTAMP:20260724T100000Z
DTSTART:20260725T100000Z
DTEND:20260725T110000Z
SUMMARY:项目评审
END:VEVENT
BEGIN:VEVENT
UID:event-002@test
DTSTAMP:20260724T100000Z
DTSTART:20260726T090000Z
DTEND:20260726T100000Z
SUMMARY:客户拜访
END:VEVENT
END:VCALENDAR
"""


ICS_NO_UID = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTAMP:20260724T100000Z
DTSTART:20260725T100000Z
SUMMARY:无 UID 事件
END:VEVENT
END:VCALENDAR
"""


def test_create_and_list_calendar_source(client: TestClient):
    resp = client.post(
        "/calendar/sources",
        json={"name": "Work", "ics_url": "https://example.com/work.ics"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Work"
    assert body["ics_url"] == "https://example.com/work.ics"
    assert body["enabled"] is True
    assert body["sync_interval_minutes"] == 30
    assert body["days_back"] == 7
    assert body["days_ahead"] == 30
    assert body["last_synced_at"] is None

    resp = client.get("/calendar/sources")
    assert resp.status_code == 200
    sources = resp.json()
    assert len(sources) == 1
    assert sources[0]["id"] == body["id"]
    assert sources[0]["name"] == "Work"


def test_patch_calendar_source(client: TestClient):
    created = client.post(
        "/calendar/sources",
        json={"name": "Personal", "ics_url": "https://example.com/personal.ics"},
    ).json()

    resp = client.patch(
        f"/calendar/sources/{created['id']}",
        json={"name": "Private", "enabled": False, "sync_interval_minutes": 60},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Private"
    assert body["enabled"] is False
    assert body["sync_interval_minutes"] == 60
    assert body["ics_url"] == "https://example.com/personal.ics"


def test_delete_calendar_source_disables_it(client: TestClient):
    created = client.post(
        "/calendar/sources",
        json={"name": "Archive", "ics_url": "https://example.com/archive.ics"},
    ).json()

    resp = client.delete(f"/calendar/sources/{created['id']}")

    assert resp.status_code == 200
    assert resp.json()["enabled"] is False


def test_sync_source_creates_readonly_calendar_items(client: TestClient, monkeypatch):
    source = client.post(
        "/calendar/sources",
        json={"name": "Work", "ics_url": "https://example.com/work.ics"},
    ).json()
    monkeypatch.setattr("app.services.calendar_sync_service.fetch_ics", lambda url: ICS_ONE)

    resp = client.post(f"/calendar/sources/{source['id']}/sync")

    assert resp.status_code == 200
    assert resp.json() == {
        "status": "success",
        "added": 1,
        "updated": 0,
        "removed": 0,
        "skipped": 0,
        "total_parsed": 1,
        "message": None,
    }
    items = client.get("/items?type=calendar").json()
    assert len(items) == 1
    assert items[0]["title"] == "项目评审"
    assert items[0]["source"] == "external_calendar"
    assert items[0]["external_source_id"] == source["id"]
    assert items[0]["external_event_id"] == "event-001@test"
    assert items[0]["is_read_only"] is True
    assert items[0]["last_imported_at"] is not None


def test_sync_source_updates_existing_event_without_duplicate(client: TestClient, monkeypatch):
    source = client.post(
        "/calendar/sources",
        json={"name": "Work", "ics_url": "https://example.com/work.ics"},
    ).json()
    monkeypatch.setattr("app.services.calendar_sync_service.fetch_ics", lambda url: ICS_ONE)
    client.post(f"/calendar/sources/{source['id']}/sync")
    monkeypatch.setattr("app.services.calendar_sync_service.fetch_ics", lambda url: ICS_UPDATED)

    resp = client.post(f"/calendar/sources/{source['id']}/sync")

    assert resp.status_code == 200
    assert resp.json()["added"] == 0
    assert resp.json()["updated"] == 1
    items = client.get("/items?type=calendar").json()
    assert len(items) == 1
    assert items[0]["title"] == "项目评审改期"
    assert items[0]["duration_minutes"] == 60


def test_sync_source_marks_missing_event_removed(client: TestClient, monkeypatch):
    source = client.post(
        "/calendar/sources",
        json={"name": "Work", "ics_url": "https://example.com/work.ics"},
    ).json()
    monkeypatch.setattr("app.services.calendar_sync_service.fetch_ics", lambda url: ICS_TWO)
    client.post(f"/calendar/sources/{source['id']}/sync")
    monkeypatch.setattr("app.services.calendar_sync_service.fetch_ics", lambda url: ICS_ONE)

    resp = client.post(f"/calendar/sources/{source['id']}/sync")

    assert resp.status_code == 200
    assert resp.json()["removed"] == 1
    items = client.get("/items?type=calendar").json()
    removed = [item for item in items if item["external_event_id"] == "event-002@test"][0]
    assert removed["external_removed_at"] is not None


def test_sync_source_skips_events_without_uid(client: TestClient, monkeypatch):
    source = client.post(
        "/calendar/sources",
        json={"name": "Work", "ics_url": "https://example.com/work.ics"},
    ).json()
    monkeypatch.setattr("app.services.calendar_sync_service.fetch_ics", lambda url: ICS_NO_UID)

    resp = client.post(f"/calendar/sources/{source['id']}/sync")

    assert resp.status_code == 200
    assert resp.json()["skipped"] == 1
    assert client.get("/items?type=calendar").json() == []


def test_sync_source_records_fetch_error(client: TestClient, monkeypatch):
    source = client.post(
        "/calendar/sources",
        json={"name": "Broken", "ics_url": "https://example.com/broken.ics"},
    ).json()

    def fail_fetch(url: str) -> str:
        raise RuntimeError("network down")

    monkeypatch.setattr("app.services.calendar_sync_service.fetch_ics", fail_fetch)

    resp = client.post(f"/calendar/sources/{source['id']}/sync")

    assert resp.status_code == 200
    assert resp.json()["status"] == "error"
    assert "network down" in resp.json()["message"]
    saved = client.get("/calendar/sources").json()[0]
    assert saved["last_sync_status"] == "error"
    assert "network down" in saved["last_sync_error"]


@pytest.fixture()
def scheduler_session(monkeypatch: pytest.MonkeyPatch) -> Iterator[Session]:
    from app.services import calendar_sync_scheduler

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr(calendar_sync_scheduler, "engine", engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)


def test_calendar_sync_scheduler_syncs_due_enabled_sources(
    scheduler_session: Session, monkeypatch: pytest.MonkeyPatch
):
    from app.services import calendar_sync_scheduler

    source = CalendarSource(name="Work", ics_url="https://example.com/work.ics")
    scheduler_session.add(source)
    scheduler_session.commit()

    synced: list[str] = []
    monkeypatch.setattr(
        "app.services.calendar_sync_scheduler.calendar_sync_service.sync_source",
        lambda session, source: synced.append(source.name),
    )

    calendar_sync_scheduler._scan_and_sync()

    assert synced == ["Work"]


def test_calendar_sync_scheduler_skips_disabled_sources(
    scheduler_session: Session, monkeypatch: pytest.MonkeyPatch
):
    from app.services import calendar_sync_scheduler

    disabled = CalendarSource(
        name="Disabled",
        ics_url="https://example.com/disabled.ics",
        enabled=False,
    )
    due = CalendarSource(
        name="Due",
        ics_url="https://example.com/due.ics",
        last_synced_at=datetime(2026, 7, 24, 0, 0, tzinfo=timezone.utc),
        sync_interval_minutes=1,
    )
    scheduler_session.add(disabled)
    scheduler_session.add(due)
    scheduler_session.commit()

    synced: list[str] = []
    monkeypatch.setattr(
        "app.services.calendar_sync_scheduler.calendar_sync_service.sync_source",
        lambda session, source: synced.append(source.name),
    )

    calendar_sync_scheduler._scan_and_sync()

    assert synced == ["Due"]
