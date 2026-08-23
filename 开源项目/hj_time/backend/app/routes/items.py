"""Items REST routes."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.db import get_session
from app.models import ItemStatus
from app.repositories import farm_repo, item_repo
from app.schemas.api import ItemCreate, ItemOut, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=list[ItemOut])
def list_items(
    status: str | None = None,
    type: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    session: Session = Depends(get_session),
) -> list[ItemOut]:
    items = item_repo.list_items(
        session, status=status, type=type, date_from=date_from, date_to=date_to
    )
    return [ItemOut.model_validate(i) for i in items]


@router.post("", response_model=ItemOut, status_code=201)
def create_item(req: ItemCreate, session: Session = Depends(get_session)) -> ItemOut:
    item = item_repo.create_item(session, req)
    return ItemOut.model_validate(item)


@router.patch("/{item_id}", response_model=ItemOut)
def update_item(
    item_id: str, req: ItemUpdate, session: Session = Depends(get_session)
) -> ItemOut:
    item = item_repo.update_item(session, item_id, req)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return ItemOut.model_validate(item)


@router.post("/{item_id}/complete", response_model=ItemOut)
def complete_item(item_id: str, session: Session = Depends(get_session)) -> ItemOut:
    """标记完成 + 农场奖励。前端点击完成按钮应调此端点，而非 PATCH。"""
    item = item_repo.get_item(session, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.is_read_only:
        raise HTTPException(status_code=400, detail="Read-only item cannot be completed")
    if item.status == ItemStatus.completed.value:
        return ItemOut.model_validate(item)
    item_repo.update_item(session, item_id, ItemUpdate(status=ItemStatus.completed))
    farm_repo.reward_for_completion(session)
    refreshed = item_repo.get_item(session, item_id)
    return ItemOut.model_validate(refreshed) if refreshed else ItemOut.model_validate(item)


@router.delete("/{item_id}", status_code=204)
def delete_item(item_id: str, session: Session = Depends(get_session)) -> None:
    ok = item_repo.delete_item(session, item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Item not found")


@router.post("/undo", response_model=dict)
def undo_last(session: Session = Depends(get_session)) -> dict:
    log = item_repo.undo_last(session)
    if log is None:
        raise HTTPException(status_code=404, detail="No operation to undo")
    return {"status": "undone", "kind": log.kind, "item_id": log.item_id}
