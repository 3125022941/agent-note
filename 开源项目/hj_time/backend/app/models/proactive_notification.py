"""ProactiveNotification ORM model. 主动消息去重 + 审计。"""
from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


class ProactiveKind(str, Enum):
    morning_briefing = "morning_briefing"
    noon_briefing = "noon_briefing"
    pre_task = "pre_task"
    idle_nudge = "idle_nudge"
    evening_review = "evening_review"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ProactiveNotification(SQLModel, table=True):
    __tablename__ = "proactive_notification"

    id: str = Field(primary_key=True, default_factory=lambda: str(uuid4()))
    kind: str  # ProactiveKind value
    target_date: date  # 用户本地日期，用于去重（一天一类一条）
    conversation_id: str = Field(foreign_key="conversation.id")
    message_id: str | None = Field(default=None, foreign_key="conversation_message.id")
    payload: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=_utcnow)
