"""Conversations REST tests."""
from __future__ import annotations

from datetime import date, datetime, timezone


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


# ---------- daily conversation + unread ----------


def test_daily_missing_returns_404(client):
    """不存在的 daily conversation 返回 404。"""
    resp = client.get("/conversations/daily/2026-08-03")
    assert resp.status_code == 404


def test_daily_roundtrip_via_proactive_repo(client):
    """通过 proactive_repo 写入主动消息后，REST 能读出。"""
    from app.models import ProactiveKind
    from app.repositories import proactive_repo

    today = date.today()
    session = app_dependency_session()
    try:
        conv = proactive_repo.get_or_create_daily_conversation(session, today)
        proactive_repo.add_proactive_message(
            session, conv.id, "🌅 早安", ProactiveKind.morning_briefing
        )
        proactive_repo.add_proactive_message(
            session, conv.id, "🌙 晚安", ProactiveKind.evening_review
        )
    finally:
        session.close()

    resp = client.get(f"/conversations/daily/{today.isoformat()}")
    assert resp.status_code == 200
    detail = resp.json()
    assert len(detail["messages"]) == 2
    assert detail["messages"][0]["role"] == "assistant"
    assert "早安" in detail["messages"][0]["content"]


def test_unread_empty(client):
    """无主动消息时 count=0。"""
    resp = client.get("/conversations/unread")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 0


def test_unread_returns_today_messages(client):
    """since 为空时返回今日全部 daily 消息。"""
    from app.models import ProactiveKind
    from app.repositories import proactive_repo

    today = date.today()
    session = app_dependency_session()
    try:
        conv = proactive_repo.get_or_create_daily_conversation(session, today)
        msg1 = proactive_repo.add_proactive_message(
            session, conv.id, "🌅 早安", ProactiveKind.morning_briefing
        )
        msg2 = proactive_repo.add_proactive_message(
            session, conv.id, "⏰ 提醒", ProactiveKind.pre_task
        )
    finally:
        session.close()

    resp = client.get("/conversations/unread")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 2
    assert body["latest_message_id"] == msg2.id
    assert body["latest_message"]["content"] == "⏰ 提醒"


def test_unread_with_since_filters(client):
    """since 之后的消息才算未读。"""
    from app.models import ProactiveKind
    from app.repositories import proactive_repo

    today = date.today()
    session = app_dependency_session()
    try:
        conv = proactive_repo.get_or_create_daily_conversation(session, today)
        msg1 = proactive_repo.add_proactive_message(
            session, conv.id, "🌅 早安", ProactiveKind.morning_briefing
        )
        msg2 = proactive_repo.add_proactive_message(
            session, conv.id, "⏰ 提醒", ProactiveKind.pre_task
        )
        msg1_id = msg1.id  # capture before session close
        msg2_id = msg2.id
    finally:
        session.close()

    # 传 since=msg1.id → 只返回 msg2
    resp = client.get("/conversations/unread", params={"since": msg1_id})
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 1
    assert body["latest_message_id"] == msg2_id

