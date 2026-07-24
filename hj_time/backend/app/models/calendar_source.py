"""Saved ICS calendar subscription source."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CalendarSource(SQLModel, table=True):
    __tablename__ = "calendar_sources"

    id: str = Field(primary_key=True, default_factory=lambda: str(uuid4()))
    name: str
    ics_url: str
    enabled: bool = Field(default=True)
    sync_interval_minutes: int = Field(default=30)
    days_back: int = Field(default=7)
    days_ahead: int = Field(default=30)
    last_synced_at: datetime | None = Field(default=None)
    last_sync_status: str | None = Field(default=None)
    last_sync_error: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
