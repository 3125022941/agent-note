"""Calendar source API and sync tests."""
from __future__ import annotations

from fastapi.testclient import TestClient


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
