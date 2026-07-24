"""OperationLog ORM model. Aligned with Flutter domain/operation.dart (before/after snapshots)."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


class OperationKind(str, Enum):
    create = "create"
    update = "update"
    complete = "complete"
    delete = "delete"
    import_calendar = "import_calendar"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class OperationLog(SQLModel, table=True):
    __tablename__ = "operation_log"

    id: str = Field(primary_key=True, default_factory=lambda: str(uuid4()))
    kind: str = Field(default=OperationKind.create.value)  # OperationKind value
    item_id: str | None = Field(default=None)
    before: dict = Field(default_factory=dict, sa_column=Column(JSON))
    after: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=_utcnow)
