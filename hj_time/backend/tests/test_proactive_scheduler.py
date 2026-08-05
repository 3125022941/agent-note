"""Proactive scheduler tests: 4 trigger scenarios + dedup."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.models import Conversation, ConversationMessage, Item, ProactiveKind, ProactiveNotification
from app.services import proactive_scheduler


@pytest.fixture()
def session(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    # proactive_scheduler 用模块级 engine
    monkeypatch.setattr(proactive_scheduler, "engine", engine)
    # 屏蔽飞书推送
    monkeypatch.setattr(
        proactive_scheduler.feishu_app_notifier, "is_configured", lambda s: False
    )
    with Session(engine) as s:
        yield s
    SQLModel.metadata.drop_all(engine)


def _make_item(session, title, *, scheduled_at=None, completed_at=None, status="open", reminded_at=None):
    item = Item(
        title=title,
        type="todo",
        status=status,
        scheduled_at=scheduled_at,
        completed_at=completed_at,
        reminded_at=reminded_at,
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


def _today_shanghai():
    tz = ZoneInfo("Asia/Shanghai")
    return datetime.now(timezone.utc).astimezone(tz).date()


# ---------- morning_briefing ----------

def test_morning_briefing_with_items(session):
    tz = ZoneInfo("Asia/Shanghai")
    today = datetime.now(timezone.utc).astimezone(tz).date()
    day_start = datetime.combine(today, datetime.min.time(), tzinfo=tz).astimezone(timezone.utc)

    _make_item(session, "站会", scheduled_at=day_start + timedelta(hours=9))
    _make_item(session, "健身", scheduled_at=day_start + timedelta(hours=14))

    proactive_scheduler.run_morning_briefing()

    # 验证 daily conversation 被创建
    from app.repositories import proactive_repo

    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "早安老大" in msgs[0].content or "早安" in msgs[0].content
    assert "2 项安排" in msgs[0].content

    # 验证 ProactiveNotification 记录
    assert proactive_repo.has_sent_today(session, ProactiveKind.morning_briefing, today)


def test_morning_briefing_empty_day(session):
    """无今日安排时也发简报，文案不同。"""
    tz = ZoneInfo("Asia/Shanghai")
    today = datetime.now(timezone.utc).astimezone(tz).date()

    proactive_scheduler.run_morning_briefing()

    from app.repositories import proactive_repo

    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "没有固定安排" in msgs[0].content


def test_morning_briefing_dedup(session):
    """同一天不重复发早间简报。"""
    tz = ZoneInfo("Asia/Shanghai")
    today = datetime.now(timezone.utc).astimezone(tz).date()

    proactive_scheduler.run_morning_briefing()
    proactive_scheduler.run_morning_briefing()  # 第二次

    from app.repositories import proactive_repo

    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1  # 只有一条


def test_morning_briefing_displays_local_time(session):
    """morning_briefing 显示本地时间而非 UTC（时区 bug 修复回归）。"""
    tz = ZoneInfo("Asia/Shanghai")
    today = datetime.now(timezone.utc).astimezone(tz).date()
    day_start = datetime.combine(today, datetime.min.time(), tzinfo=tz).astimezone(timezone.utc)
    # day_start=前日16:00 UTC，+10h => 今日 02:00 UTC => 10:00 CST
    _make_item(session, "晨会", scheduled_at=day_start + timedelta(hours=10))

    proactive_scheduler.run_morning_briefing()

    from app.repositories import proactive_repo

    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "10:00 晨会" in msgs[0].content  # 本地时间 10:00，而非 UTC 02:00
    assert "02:00" not in msgs[0].content


# ---------- noon_briefing ----------

def test_noon_briefing_with_upcoming(session):
    """午间简报列出今日剩余安排。"""
    now = datetime.now(timezone.utc)
    _make_item(session, "下午会议", scheduled_at=now + timedelta(hours=2))
    _make_item(session, "晚上健身", scheduled_at=now + timedelta(hours=5))

    proactive_scheduler.run_noon_briefing()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "2 项安排" in msgs[0].content
    assert "下午会议" in msgs[0].content
    assert "晚上健身" in msgs[0].content


def test_noon_briefing_empty(session):
    """无剩余安排时的午间简报。"""
    proactive_scheduler.run_noon_briefing()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "没有固定安排" in msgs[0].content or "轻松一下" in msgs[0].content


def test_noon_briefing_dedup(session):
    """午间简报不重复发。"""
    now = datetime.now(timezone.utc)
    _make_item(session, "下午会议", scheduled_at=now + timedelta(hours=2))

    proactive_scheduler.run_noon_briefing()
    proactive_scheduler.run_noon_briefing()  # 第二次应被跳过

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1


# ---------- pre_task_reminder ----------

def test_pre_task_reminder_writes_conversation(session):
    now = datetime.now(timezone.utc)
    _make_item(session, "马上开始", scheduled_at=now + timedelta(minutes=5))

    proactive_scheduler.run_pre_task_reminder()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "马上开始" in msgs[0].content


def test_pre_task_reminder_writes_despite_reminded_at(session):
    """reminder_scheduler 已设置 reminded_at（发过飞书）不应阻止 proactive 写对话。

    这是 proactive_scheduler 与 reminder_scheduler 解耦的核心保证：两者各自
    用独立字段去重（proactive 用 notification 表，reminder 用 reminded_at）。
    """
    now = datetime.now(timezone.utc)
    _make_item(
        session,
        "飞书已发",
        scheduled_at=now + timedelta(minutes=5),
        reminded_at=now,  # 模拟 reminder_scheduler 已处理
    )

    proactive_scheduler.run_pre_task_reminder()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "飞书已发" in msgs[0].content


def test_pre_task_reminder_dedup(session):
    """已写过 pre_task 消息的 item 不重复写对话（基于 notification 表去重）。"""
    now = datetime.now(timezone.utc)
    _make_item(session, "已提醒", scheduled_at=now + timedelta(minutes=5))

    proactive_scheduler.run_pre_task_reminder()
    proactive_scheduler.run_pre_task_reminder()  # 第二次应被跳过

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1


def test_pre_task_reminder_skips_out_of_window(session):
    """超出 15 分钟窗口的不提醒。"""
    now = datetime.now(timezone.utc)
    _make_item(session, "太远", scheduled_at=now + timedelta(minutes=30))

    proactive_scheduler.run_pre_task_reminder()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 0


# ---------- idle_nudge ----------

def test_idle_nudge_triggers_when_idle(session):
    """有 open items 且无最近对话 → 触发催办。"""
    _make_item(session, "待办 A")

    proactive_scheduler.run_idle_nudge()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "待办" in msgs[0].content or "等你" in msgs[0].content


def test_idle_nudge_skips_when_no_open_items(session):
    """没有 open items 时不催办。"""
    # 只有一个 completed item
    _make_item(session, "已完成", status="completed", completed_at=datetime.now(timezone.utc))

    proactive_scheduler.run_idle_nudge()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 0


def test_idle_nudge_max_per_day(session):
    """一天最多催办 2 次。"""
    _make_item(session, "待办 A")

    proactive_scheduler.run_idle_nudge()
    proactive_scheduler.run_idle_nudge()
    proactive_scheduler.run_idle_nudge()  # 第三次应被跳过

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    count = proactive_repo.count_idle_nudges_today(session, today)
    assert count == 2


# ---------- evening_review ----------

def test_evening_review_with_completed(session):
    """有完成项时汇总。"""
    tz = ZoneInfo("Asia/Shanghai")
    today = datetime.now(timezone.utc).astimezone(tz).date()
    day_start = datetime.combine(today, datetime.min.time(), tzinfo=tz).astimezone(timezone.utc)

    _make_item(
        session,
        "完成 A",
        scheduled_at=day_start + timedelta(hours=10),
        completed_at=day_start + timedelta(hours=11),
        status="completed",
    )

    proactive_scheduler.run_evening_review()

    from app.repositories import proactive_repo

    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "完成 1 项" in msgs[0].content
    assert "完成 A" in msgs[0].content


def test_evening_review_empty(session):
    """无完成项时也发复盘。"""
    tz = ZoneInfo("Asia/Shanghai")
    today = datetime.now(timezone.utc).astimezone(tz).date()

    proactive_scheduler.run_evening_review()

    from app.repositories import proactive_repo

    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1
    assert "还没完成" in msgs[0].content or "早点休息" in msgs[0].content


def test_evening_review_dedup(session):
    """晚间复盘不重复发。"""
    proactive_scheduler.run_evening_review()
    proactive_scheduler.run_evening_review()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 1


# ---------- disabled ----------

def test_disabled_skips_all(session, monkeypatch):
    """proactive_enabled=false 时全部跳过。"""
    # 插入一条配置
    from app.models import AppConfig
    session.add(AppConfig(key="proactive_enabled", value="false"))
    session.commit()

    _make_item(session, "待办 A")

    proactive_scheduler.run_morning_briefing()
    proactive_scheduler.run_idle_nudge()
    proactive_scheduler.run_evening_review()

    from app.repositories import proactive_repo

    today = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Shanghai")).date()
    msgs = proactive_repo.list_daily_messages(session, today)
    assert len(msgs) == 0
