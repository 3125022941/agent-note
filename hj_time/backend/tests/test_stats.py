"""Stats heatmap aggregation tests."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.models import Item
from app.repositories import stats_repo


def _make_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return engine


def _make_item(
    session,
    title,
    *,
    scheduled_at=None,
    completed_at=None,
    status="open",
):
    item = Item(
        title=title,
        type="todo",
        status=status,
        scheduled_at=scheduled_at,
        completed_at=completed_at,
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


def test_heatmap_empty_range():
    engine = _make_engine()
    try:
        with Session(engine) as session:
            from datetime import date

            result = stats_repo.heatmap(
                session, date(2026, 8, 1), date(2026, 8, 3), tz="Asia/Shanghai"
            )
            assert len(result) == 3
            for point in result:
                assert point["completed"] == 0
                assert point["scheduled"] == 0
    finally:
        SQLModel.metadata.drop_all(engine)


def test_heatmap_aggregates_completed_and_scheduled():
    """同一天完成 2 项 + 安排 3 项 → completed=2, scheduled=3。"""
    engine = _make_engine()
    try:
        tz = "Asia/Shanghai"
        tzinfo = ZoneInfo(tz)
        # 2026-08-03 10:00 上海时间 = 2026-08-03 02:00 UTC
        local_morning = datetime(2026, 8, 3, 10, 0, tzinfo=tzinfo)
        utc_morning = local_morning.astimezone(timezone.utc)

        with Session(engine) as session:
            # 3 项安排在今天
            _make_item(session, "A", scheduled_at=utc_morning)
            _make_item(session, "B", scheduled_at=utc_morning + timedelta(hours=1))
            _make_item(session, "C", scheduled_at=utc_morning + timedelta(hours=2))
            # 2 项完成（completed_at 在今天）
            _make_item(
                session,
                "D",
                scheduled_at=utc_morning,
                completed_at=utc_morning + timedelta(hours=3),
                status="completed",
            )
            _make_item(
                session,
                "E",
                completed_at=utc_morning + timedelta(hours=4),
                status="completed",
            )

            from datetime import date

            result = stats_repo.heatmap(
                session, date(2026, 8, 3), date(2026, 8, 3), tz=tz
            )
            assert len(result) == 1
            assert result[0]["date"] == "2026-08-03"
            assert result[0]["completed"] == 2
            assert result[0]["scheduled"] == 4  # A,B,C,D 有 scheduled_at；E 无
    finally:
        SQLModel.metadata.drop_all(engine)


def test_heatmap_excludes_out_of_range():
    """范围外的 items 不计数。"""
    engine = _make_engine()
    try:
        tz = "Asia/Shanghai"
        tzinfo = ZoneInfo(tz)
        local = datetime(2026, 8, 3, 12, 0, tzinfo=tzinfo)
        utc = local.astimezone(timezone.utc)

        with Session(engine) as session:
            # 范围内
            _make_item(session, "in", scheduled_at=utc, completed_at=utc, status="completed")
            # 范围外（前一天）
            _make_item(
                session,
                "out",
                scheduled_at=utc - timedelta(days=1),
                completed_at=utc - timedelta(days=1),
                status="completed",
            )

            from datetime import date

            result = stats_repo.heatmap(
                session, date(2026, 8, 3), date(2026, 8, 3), tz=tz
            )
            assert result[0]["completed"] == 1
            assert result[0]["scheduled"] == 1
    finally:
        SQLModel.metadata.drop_all(engine)


def test_heatmap_cross_timezone_boundary():
    """UTC 2026-08-03 16:00 = 上海 2026-08-04 00:00 → 计入 8/4。"""
    engine = _make_engine()
    try:
        tz = "Asia/Shanghai"
        # UTC 16:00 = 上海次日 00:00
        utc_time = datetime(2026, 8, 3, 16, 0, tzinfo=timezone.utc)

        with Session(engine) as session:
            _make_item(
                session,
                "boundary",
                scheduled_at=utc_time,
                completed_at=utc_time,
                status="completed",
            )

            from datetime import date

            # 查 8/3 → 应该 0（因为上海时间已是 8/4）
            result_3 = stats_repo.heatmap(
                session, date(2026, 8, 3), date(2026, 8, 3), tz=tz
            )
            assert result_3[0]["completed"] == 0

            # 查 8/4 → 应该 1
            result_4 = stats_repo.heatmap(
                session, date(2026, 8, 4), date(2026, 8, 4), tz=tz
            )
            assert result_4[0]["completed"] == 1
    finally:
        SQLModel.metadata.drop_all(engine)


def test_heatmap_covers_full_range():
    """返回的数组覆盖 date_from..date_to 每一天。"""
    engine = _make_engine()
    try:
        with Session(engine) as session:
            from datetime import date

            result = stats_repo.heatmap(
                session, date(2026, 8, 1), date(2026, 8, 31), tz="Asia/Shanghai"
            )
            assert len(result) == 31
            assert result[0]["date"] == "2026-08-01"
            assert result[-1]["date"] == "2026-08-31"
    finally:
        SQLModel.metadata.drop_all(engine)
