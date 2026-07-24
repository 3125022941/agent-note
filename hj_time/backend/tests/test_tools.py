"""Agent tools 单元测试。直接 invoke tool，不经过 LLM。"""
from __future__ import annotations

import pytest
from sqlmodel import Session, SQLModel, create_engine
from sqlalchemy.pool import StaticPool

from app.agent.tools import build_tools


@pytest.fixture()
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s
    SQLModel.metadata.drop_all(engine)


def _tools(session: Session):
    """返回 tool 名 -> tool 对象的字典。"""
    return {t.name: t for t in build_tools(session)}


def test_create_item_tool(session):
    t = _tools(session)
    result = t["create_item"].invoke({"title": "写周报", "type": "todo"})
    assert result["status"] == "created"
    assert result["item"]["title"] == "写周报"
    assert result["item"]["source"] == "agent"


def test_query_items_tool(session):
    t = _tools(session)
    t["create_item"].invoke({"title": "任务A", "type": "todo"})
    t["create_item"].invoke({"title": "会议B", "type": "calendar"})
    result = t["query_items"].invoke({})
    assert result["count"] == 2
    # 按类型过滤
    result = t["query_items"].invoke({"type": "calendar"})
    assert result["count"] == 1
    assert result["items"][0]["title"] == "会议B"


def test_update_item_tool(session):
    t = _tools(session)
    created = t["create_item"].invoke({"title": "初稿", "type": "memo"})
    item_id = created["item"]["id"]
    result = t["update_item"].invoke({
        "item_id": item_id,
        "title": "修订稿",
        "priority": 3,
    })
    assert result["status"] == "updated"
    assert result["item"]["title"] == "修订稿"
    assert result["item"]["priority"] == 3


def test_update_item_complete_rewards_farm(session):
    t = _tools(session)
    created = t["create_item"].invoke({"title": "完成任务", "type": "todo"})
    result = t["update_item"].invoke({
        "item_id": created["item"]["id"],
        "status": "completed",
    })
    assert result["status"] == "updated"
    assert result["item"]["status"] == "completed"
    # 完成应触发农场奖励：nutrients 0 -> 1
    from app.repositories import farm_repo
    farm = farm_repo.get_farm(session)
    assert farm.nutrients == 1


def test_update_missing_item_returns_error(session):
    t = _tools(session)
    result = t["update_item"].invoke({"item_id": "nope", "title": "x"})
    assert result["status"] == "error"


def test_delete_item_tool(session):
    t = _tools(session)
    created = t["create_item"].invoke({"title": "临时", "type": "todo"})
    result = t["delete_item"].invoke({"item_id": created["item"]["id"]})
    assert result["status"] == "deleted"
    # 删后查询应为空
    assert t["query_items"].invoke({})["count"] == 0


def test_delete_missing_returns_error(session):
    t = _tools(session)
    result = t["delete_item"].invoke({"item_id": "nope"})
    assert result["status"] == "error"


def test_undo_last_tool(session):
    t = _tools(session)
    t["create_item"].invoke({"title": "要撤销的", "type": "todo"})
    assert t["query_items"].invoke({})["count"] == 1
    result = t["undo_last"].invoke({})
    assert result["status"] == "undone"
    assert result["kind"] == "create"
    assert t["query_items"].invoke({})["count"] == 0


def test_undo_when_empty_returns_error(session):
    t = _tools(session)
    result = t["undo_last"].invoke({})
    assert result["status"] == "error"


def test_readonly_item_cannot_be_updated(session):
    t = _tools(session)
    # 直接通过 repo 创建一个只读项（模拟外部日历导入）
    from app.models import Item
    from app.schemas.api import ItemCreate, ItemSource
    item = Item(
        title="外部日历事件",
        type="calendar",
        source=ItemSource.external_calendar.value,
        is_read_only=True,
    )
    session.add(item)
    session.commit()
    session.refresh(item)

    result = t["update_item"].invoke({"item_id": item.id, "title": "改不掉"})
    assert result["status"] == "error"
    assert "只读" in result["message"]


def test_readonly_item_cannot_be_deleted(session):
    t = _tools(session)
    from app.models import Item, ItemSource
    item = Item(
        title="外部日历事件",
        type="calendar",
        source=ItemSource.external_calendar.value,
        is_read_only=True,
    )
    session.add(item)
    session.commit()
    session.refresh(item)

    result = t["delete_item"].invoke({"item_id": item.id})
    assert result["status"] == "error"
    assert "只读" in result["message"]
