"""Agent tools. 绑定 DB session 的 LangChain @tool 工厂.

用法: tools = build_tools(session) 返回绑定该 session 的 tool 列表,
交给 create_react_agent。
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from langchain_core.tools import tool
from sqlmodel import Session, or_, select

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
        keyword: str | None = None,
    ) -> dict:
        """查询计划项。status: open/completed；type: calendar/todo/memo；
        date_from/date_to: ISO 8601 时间范围；keyword: 标题/标签模糊搜索。均可选。
        """
        items = item_repo.list_items(
            session,
            status=status,
            type=type,
            date_from=datetime.fromisoformat(date_from) if date_from else None,
            date_to=datetime.fromisoformat(date_to) if date_to else None,
        )
        if keyword:
            kw = keyword.lower()
            items = [i for i in items if kw in i.title.lower() or any(kw in t.lower() for t in (i.tags or []))]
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
    def complete_item(item_id: str) -> dict:
        """标记计划项为已完成，并给农场奖励（+1 养分，满 3 升级）。
        比 update_item(status=completed) 更语义化，推荐用于"完成 xxx"场景。
        """
        existing = item_repo.get_item(session, item_id)
        if existing is None:
            return {"status": "error", "message": "计划项不存在"}
        if existing.is_read_only:
            return {"status": "error", "message": "该计划项为只读（外部日历），不可修改"}
        if existing.status == ItemStatus.completed.value:
            return {"status": "ok", "message": "该项已完成，无需重复操作", "item": _item_to_dict(existing)}

        update = ItemUpdate(status=ItemStatus.completed)
        item = item_repo.update_item(session, item_id, update)
        farm = farm_repo.reward_for_completion(session)
        return {
            "status": "completed",
            "item": _item_to_dict(item) if item else None,
            "farm": {"nutrients": farm.nutrients, "growth_stage": farm.growth_stage, "leveled_up": farm.nutrients == 0},
        }

    @tool
    def reschedule_item(item_id: str, new_scheduled_at: str, duration_minutes: int | None = None) -> dict:
        """改期计划项。new_scheduled_at: ISO 8601 新时间。
        可选 duration_minutes 同步调整时长。推荐用于"把 xxx 改到..."场景。
        """
        existing = item_repo.get_item(session, item_id)
        if existing is None:
            return {"status": "error", "message": "计划项不存在"}
        if existing.is_read_only:
            return {"status": "error", "message": "该计划项为只读（外部日历），不可修改"}

        fields: dict[str, Any] = {"scheduled_at": datetime.fromisoformat(new_scheduled_at)}
        if duration_minutes is not None:
            fields["duration_minutes"] = duration_minutes
        update = ItemUpdate(**fields)
        item = item_repo.update_item(session, item_id, update)
        return {
            "status": "rescheduled",
            "old_scheduled_at": existing.scheduled_at.isoformat() if existing.scheduled_at else None,
            "item": _item_to_dict(item) if item else None,
        }

    @tool
    def batch_complete(item_ids: list[str]) -> dict:
        """批量标记完成。item_ids: 计划项 id 列表。
        返回每项的处理结果。自动跳过只读项和已完成项。
        """
        results = []
        farm_rewarded = 0
        for item_id in item_ids:
            existing = item_repo.get_item(session, item_id)
            if existing is None:
                results.append({"item_id": item_id, "status": "error", "message": "不存在"})
                continue
            if existing.is_read_only:
                results.append({"item_id": item_id, "status": "skipped", "message": "只读"})
                continue
            if existing.status == ItemStatus.completed.value:
                results.append({"item_id": item_id, "status": "skipped", "message": "已完成"})
                continue
            item_repo.update_item(session, item_id, ItemUpdate(status=ItemStatus.completed))
            farm_repo.reward_for_completion(session)
            farm_rewarded += 1
            results.append({"item_id": item_id, "status": "completed", "title": existing.title})
        return {"results": results, "completed_count": farm_rewarded}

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
    def import_calendar(
        ics_url: str | None = None,
        ics_text: str | None = None,
        days_ahead: int = 30,
        days_back: int = 7,
    ) -> dict:
        """从 ICS 文本或 URL 导入日历事件为计划项（只读，source=external_calendar）。
        ics_url: ICS 文件 URL（如 Google 日历公开链接）；
        ics_text: 直接传入 ICS 文本。二选一。
        days_ahead/days_back: 导入范围（相对今天）。默认前 7 天到后 30 天。
        """
        from datetime import timedelta
        from app.services.calendar_import_service import parse_ics, fetch_ics

        if not ics_url and not ics_text:
            return {"status": "error", "message": "需要提供 ics_url 或 ics_text"}

        now = datetime.now(timezone.utc)
        date_from = now - timedelta(days=days_back)
        date_to = now + timedelta(days=days_ahead)

        try:
            text = ics_text if ics_text else fetch_ics(ics_url)
        except Exception as e:
            return {"status": "error", "message": f"获取 ICS 失败: {e}"}

        try:
            events = parse_ics(text, date_from=date_from, date_to=date_to)
        except Exception as e:
            return {"status": "error", "message": f"解析 ICS 失败: {e}"}

        # 按 external_event_id 去重：已存在的跳过
        from app.models import Item as _Item
        existing_ext_ids = {
            ext_id for ext_id in session.exec(select(_Item.external_event_id)).all() if ext_id
        }

        added = 0
        skipped = 0
        for ev in events:
            if ev.uid and ev.uid in existing_ext_ids:
                skipped += 1
                continue
            req = ItemCreate(
                type=ItemType.calendar.value,
                title=ev.title,
                scheduled_at=ev.start,
                duration_minutes=ev.duration_minutes,
                time_zone=str(ev.start.tzinfo) if ev.start.tzinfo else None,
                source=ItemSource.external_calendar,
                external_event_id=ev.uid,
                is_read_only=True,
            )
            item_repo.create_item(session, req)
            added += 1

        return {"status": "imported", "added": added, "skipped": skipped, "total_parsed": len(events)}

    @tool
    def undo_last() -> dict:
        """撤销最近一次操作（创建/修改/删除/完成）。"""
        log = item_repo.undo_last(session)
        if log is None:
            return {"status": "error", "message": "没有可撤销的操作"}
        return {"status": "undone", "kind": log.kind, "item_id": log.item_id}

    return [create_item, query_items, update_item, complete_item, reschedule_item, batch_complete, delete_item, import_calendar, undo_last]
