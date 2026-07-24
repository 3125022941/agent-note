"""Items REST CRUD tests."""
from __future__ import annotations

from datetime import datetime, timezone


def _create(client, **overrides):
    payload = {"title": "Write spec", "type": "todo"}
    payload.update(overrides)
    resp = client.post("/items", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_create_and_list(client):
    item = _create(client, title="Morning run", type="todo")
    assert item["title"] == "Morning run"
    assert item["status"] == "open"
    assert item["source"] == "user"
    assert item["id"]

    resp = client.get("/items")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["id"] == item["id"]


def test_list_filter_by_type(client):
    _create(client, title="Meeting", type="calendar")
    _create(client, title="Buy milk", type="todo")
    resp = client.get("/items", params={"type": "calendar"})
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["type"] == "calendar"


def test_list_filter_by_status(client):
    item = _create(client, title="Task", type="todo")
    client.patch(f"/items/{item['id']}", json={"status": "completed"})
    resp = client.get("/items", params={"status": "completed"})
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["status"] == "completed"


def test_update_item(client):
    item = _create(client, title="Draft", type="memo")
    resp = client.patch(
        f"/items/{item['id']}",
        json={"title": "Draft v2", "priority": 5, "tags": ["work", "urgent"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["title"] == "Draft v2"
    assert body["priority"] == 5
    assert body["tags"] == ["work", "urgent"]


def test_update_missing_returns_404(client):
    resp = client.patch("/items/nope", json={"title": "x"})
    assert resp.status_code == 404


def test_delete_item(client):
    item = _create(client, title="Temp", type="todo")
    resp = client.delete(f"/items/{item['id']}")
    assert resp.status_code == 204
    remaining = client.get("/items").json()
    assert all(i["id"] != item["id"] for i in remaining)


def test_delete_missing_returns_404(client):
    assert client.delete("/items/nope").status_code == 404


def test_scheduled_at_persists(client):
    when = "2026-07-24T14:30:00+00:00"
    item = _create(client, title="Meeting", type="calendar", scheduled_at=when)
    assert item["scheduled_at"] is not None
    resp = client.get("/items", params={"date_from": "2026-07-24T00:00:00+00:00"})
    assert len(resp.json()) == 1


def test_undo_create(client):
    item = _create(client, title="Will undo", type="todo")
    assert len(client.get("/items").json()) == 1
    resp = client.post("/items/undo")
    assert resp.status_code == 200
    assert resp.json()["kind"] == "create"
    assert len(client.get("/items").json()) == 0
