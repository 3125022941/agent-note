"""Item.completed_at field maintenance + backfill tests."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine
from sqlalchemy import text

from app.models import Item
from app.repositories import item_repo
from app.schemas.api import ItemCreate, ItemUpdate
from app.models import ItemStatus


def _make_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return engine


def test_open_to_completed_sets_completed_at():
    engine = _make_engine()
    try:
        with Session(engine) as session:
            item = item_repo.create_item(
                session,
                ItemCreate(title="Task A", type="todo"),
            )
            assert item.completed_at is None

            updated = item_repo.update_item(
                session,
                item.id,
                ItemUpdate(status=ItemStatus.completed),
            )
            assert updated.status == "completed"
            assert updated.completed_at is not None
    finally:
        SQLModel.metadata.drop_all(engine)


def test_completed_to_open_clears_completed_at():
    engine = _make_engine()
    try:
        with Session(engine) as session:
            item = item_repo.create_item(
                session,
                ItemCreate(title="Task B", type="todo"),
            )
            # 先完成
            item_repo.update_item(
                session, item.id, ItemUpdate(status=ItemStatus.completed)
            )
            # 再改回 open
            updated = item_repo.update_item(
                session, item.id, ItemUpdate(status=ItemStatus.open)
            )
            assert updated.status == "open"
            assert updated.completed_at is None
    finally:
        SQLModel.metadata.drop_all(engine)


def test_update_other_fields_does_not_touch_completed_at():
    """仅改 title 不应影响 completed_at。"""
    engine = _make_engine()
    try:
        with Session(engine) as session:
            item = item_repo.create_item(
                session,
                ItemCreate(title="Task C", type="todo"),
            )
            item_repo.update_item(
                session, item.id, ItemUpdate(status=ItemStatus.completed)
            )
            before = item_repo.get_item(session, item.id).completed_at

            item_repo.update_item(
                session, item.id, ItemUpdate(title="Task C renamed")
            )
            after = item_repo.get_item(session, item.id)
            assert after.title == "Task C renamed"
            assert after.status == "completed"
            # completed_at 不应被清空
            assert after.completed_at is not None
    finally:
        SQLModel.metadata.drop_all(engine)


def test_backfill_completed_at():
    """回填：status=completed 且 completed_at IS NULL → 用 updated_at 填充。"""
    engine = _make_engine()
    try:
        with Session(engine) as session:
            # 直接插一条 completed 但无 completed_at 的旧数据
            old_updated = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
            item = Item(
                title="Legacy",
                type="todo",
                status="completed",
                completed_at=None,
                updated_at=old_updated,
            )
            session.add(item)
            session.commit()
            session.refresh(item)

            # 回填
            session.exec(
                text(
                    "UPDATE items SET completed_at = updated_at "
                    "WHERE status = 'completed' AND completed_at IS NULL"
                )
            )
            session.commit()
            session.refresh(item)

            assert item.completed_at is not None
            # completed_at 应等于 updated_at（SQLite 存储 naive datetime）
            assert item.completed_at.replace(tzinfo=None) == old_updated.replace(tzinfo=None)
    finally:
        SQLModel.metadata.drop_all(engine)


def test_backfill_is_idempotent():
    """二次回填不改变已有 completed_at。"""
    engine = _make_engine()
    try:
        with Session(engine) as session:
            original = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
            item = Item(
                title="Legacy",
                type="todo",
                status="completed",
                completed_at=original,
                updated_at=datetime(2026, 7, 2, 12, 0, tzinfo=timezone.utc),
            )
            session.add(item)
            session.commit()
            session.refresh(item)

            # 回填不应改变已有 completed_at
            session.exec(
                text(
                    "UPDATE items SET completed_at = updated_at "
                    "WHERE status = 'completed' AND completed_at IS NULL"
                )
            )
            session.commit()
            session.refresh(item)

            # SQLite 存储 naive datetime，比较时去掉 tzinfo
            assert item.completed_at.replace(tzinfo=None) == original.replace(tzinfo=None)
    finally:
        SQLModel.metadata.drop_all(engine)


def test_open_items_not_backfilled():
    """open 状态的 items 不应被回填。"""
    engine = _make_engine()
    try:
        with Session(engine) as session:
            item = Item(
                title="Open item",
                type="todo",
                status="open",
                completed_at=None,
                updated_at=datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc),
            )
            session.add(item)
            session.commit()

            session.exec(
                text(
                    "UPDATE items SET completed_at = updated_at "
                    "WHERE status = 'completed' AND completed_at IS NULL"
                )
            )
            session.commit()
            session.refresh(item)

            assert item.completed_at is None
    finally:
        SQLModel.metadata.drop_all(engine)
