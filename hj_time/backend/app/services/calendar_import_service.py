"""ICS 日历导入服务：解析 .ics 文本/URL，返回标准化事件列表。

供 import_calendar Agent 工具调用，也可被 REST 端点复用。
不直接写库，由调用方决定如何持久化（去重、source=external_calendar）。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterator

import httpx
from icalendar import Calendar


@dataclass
class ImportedEvent:
    """标准化后的日历事件，可直接映射到 ItemCreate。"""
    uid: str | None
    title: str
    start: datetime
    end: datetime | None
    location: str | None
    description: str | None

    @property
    def duration_minutes(self) -> int | None:
        if self.end is None:
            return None
        delta = self.end - self.start
        return max(1, int(delta.total_seconds() // 60))


def _to_datetime(value) -> datetime:
    """icalendar 的日期/时间统一转 datetime（naive 视为 UTC）。"""
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=__import__("datetime").timezone.utc)
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=__import__("datetime").timezone.utc)
    raise TypeError(f"Unsupported date type: {type(value)}")


def parse_ics(ics_text: str, *, date_from: datetime | None = None, date_to: datetime | None = None) -> list[ImportedEvent]:
    """解析 ICS 文本，返回事件列表。

    可选 date_from/date_to 过滤（基于事件开始时间）。
    支持 VEVENT，忽略 VTODO/VJOURNAL。
    """
    cal = Calendar.from_ical(ics_text)
    events: list[ImportedEvent] = []
    for component in cal.walk("VEVENT"):
        uid = str(component.get("uid", "")) or None
        summary = str(component.get("summary", "") or "").strip()
        if not summary:
            continue
        dtstart = component.get("dtstart")
        if dtstart is None:
            continue
        try:
            start = _to_datetime(dtstart.dt)
        except (TypeError, AttributeError):
            continue

        if date_from and start < date_from:
            continue
        if date_to and start > date_to:
            continue

        dtend = component.get("dtend")
        end = None
        if dtend is not None:
            try:
                end = _to_datetime(dtend.dt)
            except (TypeError, AttributeError):
                end = None

        location = str(component.get("location", "") or None) or None
        description = str(component.get("description", "") or None) or None
        events.append(ImportedEvent(
            uid=uid, title=summary, start=start, end=end,
            location=location, description=description,
        ))
    events.sort(key=lambda e: e.start)
    return events


def fetch_ics(url: str, *, timeout: float = 15.0) -> str:
    """从 URL 拉取 ICS 文本。"""
    with httpx.Client(timeout=timeout) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return resp.text
