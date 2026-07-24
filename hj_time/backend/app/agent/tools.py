"""Agent tools. 绑定 DB session 的 LangChain @tool 工厂.

用法: tools = build_tools(session) 返回绑定该 session 的 tool 列表,
交给 create_react_agent。
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from langchain_core.tools import tool
from sqlmodel import Session

from app.models import ItemSource, ItemStatus, ItemType
from app.repositories import conversation_repo, farm_repo, item_repo
from app.schemas.api import ItemCreate, ItemUpdate


def _item_to_dict(item: Any) -> dict:
    """通过 ItemOut schema 转换，避免 SQLModel 对象在 session 操作后 model_dump 返回空。"""
    from app.schemas.api import ItemOut
    return ItemOut.model_validate(item).model_dump(mode="json")


def build_tools(session: Session) -> list:
    """构建绑定到指定 session 的 tool 列表。"""

    @tool
    def create_item(
        title: str,
        type: str = "todo",
        scheduled_at: str | None = None,
        duration_minutes: int | None = None,
        time_zone: str | None = None,
        priority: int | None = None,
        recurrence: str | None = None,
        tags: list[str] | None = None,
    ) -> dict:
        """创建一个计划项。scheduled_at 格式 ISO 8601（如 2026-07-24T15:00:00+08:00）。
        type 取值: calendar / todo / memo。
        """
        req = ItemCreate(
            title=title,
            type=ItemType(type),
            scheduled_at=datetime.fromisoformat(scheduled_at) if scheduled_at else None,
            duration_minutes=duration_minutes,
            time_zone=time_zone,
            priority=priority,
            recurrence=recurrence,
            tags=tags or [],
            source=ItemSource.agent,
        )
        item = item_repo.create_item(session, req)
        return {"status": "created", "item": _item_to_dict(item)}

    @tool
    def query_items(
        status: str | None = None,
        type: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> dict:
        """查询计划项。status: open/completed；type: calendar/todo/memo；
        date_from/date_to: ISO 8601 时间范围。均可选。
        """
        items = item_repo.list_items(
            session,
            status=status,
            type=type,
            date_from=datetime.fromisoformat(date_from) if date_from else None,
            date_to=datetime.fromisoformat(date_to) if date_to else None,
        )
        return {"items": [_item_to_dict(i) for i in items], "count": len(items)}

    @tool
    def update_item(
        item_id: str,
        title: str | None = None,
        scheduled_at: str | None = None,
        duration_minutes: int | None = None,
        priority: int | None = None,
        status: str | None = None,
        tags: list[str] | None = None,
    ) -> dict:
        """修改计划项。只传需要改的字段。status: open/completed。
        注意：外部日历导入的只读项不可修改。
        """
        existing = item_repo.get_item(session, item_id)
        if existing is None:
            return {"status": "error", "message": "计划项不存在"}
        if existing.is_read_only:
            return {"status": "error", "message": "该计划项为只读（外部日历），不可修改"}

        fields: dict[str, Any] = {
            "title": title,
            "scheduled_at": datetime.fromisoformat(scheduled_at) if scheduled_at else None,
            "duration_minutes": duration_minutes,
            "priority": priority,
            "status": status,
            "tags": tags,
        }
        # 只传非 None 字段，避免覆盖未指定的 NOT NULL 字段
        update = ItemUpdate(**{k: v for k, v in fields.items() if v is not None})
        item = item_repo.update_item(session, item_id, update)
        if item and status == ItemStatus.completed.value:
            farm_repo.reward_for_completion(session)
        return {"status": "updated", "item": _item_to_dict(item) if item else None}

    @tool
    def delete_item(item_id: str) -> dict:
        """删除计划项。外部日历导入的只读项不可删除。"""
        existing = item_repo.get_item(session, item_id)
        if existing is None:
            return {"status": "error", "message": "计划项不存在"}
        if existing.is_read_only:
            return {"status": "error", "message": "该计划项为只读（外部日历），不可删除"}
        item_repo.delete_item(session, item_id)
        return {"status": "deleted", "item_id": item_id}

    @tool
    def undo_last() -> dict:
        """撤销最近一次操作（创建/修改/删除）。"""
        log = item_repo.undo_last(session)
        if log is None:
            return {"status": "error", "message": "没有可撤销的操作"}
        return {"status": "undone", "kind": log.kind, "item_id": log.item_id}

    return [create_item, query_items, update_item, delete_item, undo_last]
