"""Statistics repository: heatmap aggregation."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import or_
from sqlmodel import Session, select

from app.models import Item


def _to_local_date(dt: datetime | None, tz: ZoneInfo) -> date | None:
    """UTC datetime → 用户本地时区 date。"""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(tz).date()


def heatmap(
    session: Session,
    date_from: date,
    date_to: date,
    tz: str = "Asia/Shanghai",
) -> list[dict]:
    """返回 [{date, completed, scheduled}, ...] 覆盖 date_from..date_to 每一天。

    - completed: 按 completed_at (转 tz) 日期分组计数
    - scheduled: 按 scheduled_at (转 tz) 日期分组计数（open+completed 都算）
    """
    try:
        tzinfo = ZoneInfo(tz)
    except Exception:  # noqa: BLE001
        tzinfo = ZoneInfo("Asia/Shanghai")

    # 时间范围扩展 1 天，避免边界时区差异漏算
    range_start_utc = (
        datetime.combine(date_from, datetime.min.time(), tzinfo=tzinfo).astimezone(timezone.utc)
        - timedelta(days=1)
    )
    range_end_utc = (
        datetime.combine(date_to + timedelta(days=1), datetime.min.time(), tzinfo=tzinfo).astimezone(timezone.utc)
        + timedelta(days=1)
    )

    sched_cond = (
        Item.scheduled_at.is_not(None)  # type: ignore[union-attr]
        & (Item.scheduled_at >= range_start_utc)
        & (Item.scheduled_at <= range_end_utc)
    )
    comp_cond = (
        Item.completed_at.is_not(None)  # type: ignore[union-attr]
        & (Item.completed_at >= range_start_utc)
        & (Item.completed_at <= range_end_utc)
    )
    stmt = select(Item).where(or_(sched_cond, comp_cond))
    items = list(session.exec(stmt).all())

    completed_map: dict[date, int] = defaultdict(int)
    scheduled_map: dict[date, int] = defaultdict(int)
    for it in items:
        sched_d = _to_local_date(it.scheduled_at, tzinfo)
        if sched_d and date_from <= sched_d <= date_to:
            scheduled_map[sched_d] += 1
        comp_d = _to_local_date(it.completed_at, tzinfo)
        if comp_d and date_from <= comp_d <= date_to:
            completed_map[comp_d] += 1

    result: list[dict] = []
    cur = date_from
    while cur <= date_to:
        result.append({
            "date": cur.isoformat(),
            "completed": completed_map.get(cur, 0),
            "scheduled": scheduled_map.get(cur, 0),
        })
        cur += timedelta(days=1)
    return result
