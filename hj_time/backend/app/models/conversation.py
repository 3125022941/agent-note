"""Conversation + ConversationMessage ORM models (persisted dialog history)."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Conversation(SQLModel, table=True):
    __tablename__ = "conversation"

    id: str = Field(primary_key=True, default_factory=lambda: str(uuid4()))
    title: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)


class ConversationMessage(SQLModel, table=True):
    __tablename__ = "conversation_message"

    id: str = Field(primary_key=True, default_factory=lambda: str(uuid4()))
    conversation_id: str = Field(foreign_key="conversation.id", index=True)
    role: str  # user / assistant
    content: str
    tool_events: str | None = Field(default=None)  # JSON-encoded event stream
    created_at: datetime = Field(default_factory=_utcnow)
