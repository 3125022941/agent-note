"""PlannerItem ORM model. Fields aligned with Flutter domain/item.dart."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


class ItemType(str, Enum):
    calendar = "calendar"
    todo = "todo"
    memo = "memo"


class ItemStatus(str, Enum):
    open = "open"
    completed = "completed"


class ItemSource(str, Enum):
    user = "user"
    external_calendar = "external_calendar"
    agent = "agent"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Item(SQLModel, table=True):
    __tablename__ = "items"

    id: str = Field(primary_key=True, default_factory=lambda: str(uuid4()))
    type: str = Field(default=ItemType.todo.value)  # ItemType value
    title: str
    scheduled_at: datetime | None = Field(default=None)
    duration_minutes: int | None = Field(default=None)
    time_zone: str | None = Field(default=None)
    priority: int | None = Field(default=None)
    recurrence: str | None = Field(default=None)
    status: str = Field(default=ItemStatus.open.value)  # ItemStatus value
    tags: list = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
    source_conversation_id: str | None = Field(default=None)
    source: str = Field(default=ItemSource.user.value)  # ItemSource value
    external_source_id: str | None = Field(default=None)
    external_event_id: str | None = Field(default=None)
    is_read_only: bool = Field(default=False)
    last_imported_at: datetime | None = Field(default=None)
    external_removed_at: datetime | None = Field(default=None)
    reminded_at: datetime | None = Field(default=None)  # 已推送提醒的时间，避免重复
    completed_at: datetime | None = Field(default=None)  # status → completed 时设置
