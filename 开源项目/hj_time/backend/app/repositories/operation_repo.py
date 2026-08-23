"""OperationLog repository."""
from __future__ import annotations

from sqlmodel import Session, select

from app.models import OperationLog


def list_operations(session: Session, limit: int = 50) -> list[OperationLog]:
    stmt = select(OperationLog).order_by(OperationLog.created_at.desc()).limit(limit)
    return list(session.exec(stmt).all())
