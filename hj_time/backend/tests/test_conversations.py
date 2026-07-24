"""Conversations REST tests."""
from __future__ import annotations


def test_list_empty(client):
    resp = client.get("/conversations")
    assert resp.status_code == 200
    assert resp.json() == []


def test_get_missing_returns_404(client):
    resp = client.get("/conversations/nope")
    assert resp.status_code == 404


def test_conversation_roundtrip_via_repo(client):
    """REST in phase 1 is read-only (writes happen via agent in phase 2).
    Verify the read path works by seeding through the DB directly."""
    from app.repositories import conversation_repo

    session = app_dependency_session()
    try:
        conv = conversation_repo.create_conversation(session, "First chat")
        conv_id = conv.id  # capture before session closes
        conversation_repo.add_message(session, conv_id, "user", "hello")
        conversation_repo.add_message(session, conv_id, "assistant", "hi there")
    finally:
        session.close()

    resp = client.get("/conversations")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["title"] == "First chat"

    resp = client.get(f"/conversations/{conv_id}")
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["conversation"]["id"] == conv_id
    assert len(detail["messages"]) == 2
    assert detail["messages"][0]["role"] == "user"
    assert detail["messages"][0]["content"] == "hello"
    assert detail["messages"][1]["role"] == "assistant"


def app_dependency_session():
    """Resolve the overridden session factory registered on the app."""
    from app.db import get_session
    from app.main import app

    factory = app.dependency_overrides[get_session]
    return next(factory())
