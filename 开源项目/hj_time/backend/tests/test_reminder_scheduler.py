"""reminder_scheduler 测试：扫描逻辑 + 标记 reminded_at。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.models import Item, ItemStatus
from app.services import feishu_notifier
from app.services import reminder_scheduler


@pytest.fixture()
def session(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    # 让 _scan_and_remind 用这个 engine
    monkeypatch.setattr(reminder_scheduler, "engine", engine)
    with Session(engine) as s:
        yield s
    SQLModel.metadata.drop_all(engine)


def _make_item(session, title, scheduled_at, reminded_at=None, status="open"):
    item = Item(
        title=title,
        type="calendar",
        status=status,
        scheduled_at=scheduled_at,
        reminded_at=reminded_at,
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


def test_scan_picks_up_due_unreminded_items(session, monkeypatch):
    now = datetime.now(timezone.utc)
    # 5 分钟后开始 → 在 15 分钟窗口内
    due = _make_item(session, "即将开始", now + timedelta(minutes=5))
    # 已提醒过 → 跳过
    _make_item(session, "已提醒", now + timedelta(minutes=5), reminded_at=now)
    # 20 分钟后 → 超出窗口
    _make_item(session, "太远", now + timedelta(minutes=20))

    pushed: list[str] = []
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.is_configured",
        lambda s: True,
    )
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.send_reminder",
        lambda s, title, when: pushed.append(title) or True,
    )

    reminder_scheduler._scan_and_remind()

    assert pushed == ["即将开始"]
    # due item 被标记 reminded_at
    session.refresh(due)
    assert due.reminded_at is not None


def test_scan_skips_completed_items(session, monkeypatch):
    now = datetime.now(timezone.utc)
    _make_item(session, "已完成", now + timedelta(minutes=5), status="completed")

    pushed: list[str] = []
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.is_configured",
        lambda s: True,
    )
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.send_reminder",
        lambda s, title, when: pushed.append(title) or True,
    )
    reminder_scheduler._scan_and_remind()
    assert pushed == []


def test_scan_skips_past_items(session, monkeypatch):
    now = datetime.now(timezone.utc)
    # 已过时间 → 跳过
    _make_item(session, "已过期", now - timedelta(minutes=5))

    pushed: list[str] = []
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.is_configured",
        lambda s: True,
    )
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.send_reminder",
        lambda s, title, when: pushed.append(title) or True,
    )
    reminder_scheduler._scan_and_remind()
    assert pushed == []


def test_scan_no_items_when_empty(session, monkeypatch):
    pushed: list[str] = []
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.is_configured",
        lambda s: True,
    )
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.send_reminder",
        lambda s, title, when: pushed.append(title) or True,
    )
    reminder_scheduler._scan_and_remind()
    assert pushed == []


def test_scan_marks_reminded_even_if_push_fails(session, monkeypatch):
    """推送失败也标记 reminded_at，避免刷屏（失败靠日志）。"""
    now = datetime.now(timezone.utc)
    due = _make_item(session, "推送失败项", now + timedelta(minutes=5))
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.is_configured",
        lambda s: True,
    )
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.send_reminder",
        lambda s, title, when: False,
    )
    monkeypatch.setattr(
        feishu_notifier,
        "send_reminder",
        lambda s, title, when: pytest.fail("should not fallback to group webhook"),
    )
    reminder_scheduler._scan_and_remind()
    session.refresh(due)
    assert due.reminded_at is not None


def test_scan_does_not_fallback_to_webhook_when_app_not_configured(session, monkeypatch):
    """应用机器人未配置时不回退群机器人 webhook。"""
    now = datetime.now(timezone.utc)
    due = _make_item(session, "未配置应用机器人", now + timedelta(minutes=5))
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.is_configured",
        lambda s: False,
    )
    monkeypatch.setattr(
        "app.services.reminder_scheduler.feishu_app_notifier.send_reminder",
        lambda s, title, when: pytest.fail("should not send app reminder when unconfigured"),
    )
    monkeypatch.setattr(
        feishu_notifier,
        "send_reminder",
        lambda s, title, when: pytest.fail("should not fallback to group webhook"),
    )

    reminder_scheduler._scan_and_remind()

    session.refresh(due)
    assert due.reminded_at is not None
