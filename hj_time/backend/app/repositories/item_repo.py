"""Item repository: CRUD + query."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models import Item, ItemStatus, OperationKind, OperationLog
from app.schemas.api import ItemCreate, ItemUpdate


def _log_operation(
    session: Session,
    kind: OperationKind,
    item_id: str,
    before: dict | None = None,
    after: dict | None = None,
) -> OperationLog:
    log = OperationLog(
        kind=kind.value,
        item_id=item_id,
        before=before or {},
        after=after or {},
    )
    session.add(log)
    return log


def create_item(session: Session, req: ItemCreate) -> Item:
    item = Item(
        type=req.type.value,
        title=req.title,
        scheduled_at=req.scheduled_at,
        duration_minutes=req.duration_minutes,
        time_zone=req.time_zone,
        priority=req.priority,
        recurrence=req.recurrence,
        tags=list(req.tags),
        source=req.source.value,
        external_source_id=req.external_source_id,
        external_event_id=req.external_event_id,
        is_read_only=req.is_read_only,
    )
    session.add(item)
    session.flush()
    _log_operation(
        session, OperationKind.create, item.id, before={}, after=item.model_dump(mode="json")
    )
    session.commit()
    session.refresh(item)
    return item


def get_item(session: Session, item_id: str) -> Item | None:
    return session.get(Item, item_id)


def list_items(
    session: Session,
    *,
    status: str | None = None,
    type: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[Item]:
    stmt = select(Item)
    if status:
        stmt = stmt.where(Item.status == status)
    if type:
        stmt = stmt.where(Item.type == type)
    if date_from:
        stmt = stmt.where(Item.scheduled_at >= date_from)
    if date_to:
        stmt = stmt.where(Item.scheduled_at <= date_to)
    stmt = stmt.order_by(Item.scheduled_at.asc().nullslast(), Item.created_at.asc())
    return list(session.exec(stmt).all())


def update_item(session: Session, item_id: str, req: ItemUpdate) -> Item | None:
    item = session.get(Item, item_id)
    if item is None:
        return None
    before = item.model_dump(mode="json")
    changed = False
    for field, value in req.model_dump(exclude_unset=True).items():
        if field == "type" and value is not None:
            value = value.value
        if field == "status" and value is not None:
            value = value.value
        setattr(item, field, value)
        changed = True
    if changed:
        item.updated_at = datetime.now(timezone.utc)
        # 维护 completed_at：open→completed 设置；completed→open 清空
        before_status = before.get("status")
        if item.status == ItemStatus.completed.value and before_status != ItemStatus.completed.value:
            item.completed_at = datetime.now(timezone.utc)
        elif item.status == ItemStatus.open.value and before_status == ItemStatus.completed.value:
            item.completed_at = None
        _log_operation(
            session,
            OperationKind.update,
            item.id,
            before=before,
            after=item.model_dump(mode="json"),
        )
        session.add(item)
        session.commit()
        session.refresh(item)
    return item


def delete_item(session: Session, item_id: str) -> bool:
    item = session.get(Item, item_id)
    if item is None:
        return False
    before = item.model_dump(mode="json")
    session.delete(item)
    _log_operation(session, OperationKind.delete, item.id, before=before, after={})
    session.commit()
    return True


def undo_last(session: Session) -> OperationLog | None:
    """Revert the most recent operation. Returns the log that was reverted, or None."""
    stmt = select(OperationLog).order_by(OperationLog.created_at.desc())
    last = session.exec(stmt).first()
    if last is None:
        return None
    kind = last.kind
    if kind == OperationKind.create.value:
        if last.item_id:
            obj = session.get(Item, last.item_id)
            if obj:
                session.delete(obj)
    elif kind in (OperationKind.update.value, OperationKind.complete.value):
        if last.item_id and last.before:
            obj = session.get(Item, last.item_id)
            if obj:
                for k, v in last.before.items():
                    setattr(obj, k, v)
                session.add(obj)
    elif kind == OperationKind.delete.value:
        if last.after:
            obj = Item(**last.after)
            session.add(obj)
    session.delete(last)
    session.commit()
    return last
