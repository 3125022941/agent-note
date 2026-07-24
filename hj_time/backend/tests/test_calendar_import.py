"""calendar_import_service 单元测试。"""
from __future__ import annotations

from datetime import datetime, timezone

from app.services.calendar_import_service import parse_ics


SAMPLE_ICS = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:event-001@test
DTSTAMP:20260724T100000Z
DTSTART:20260725T100000Z
DTEND:20260725T110000Z
SUMMARY:项目评审
LOCATION:会议室A
DESCRIPTION:季度评审
END:VEVENT
BEGIN:VEVENT
UID:event-002@test
DTSTAMP:20260724T100000Z
DTSTART:20260726T140000Z
DTEND:20260726T150000Z
SUMMARY:客户拜访
END:VEVENT
BEGIN:VEVENT
UID:event-003@test
DTSTAMP:20260724T100000Z
DTSTART:20200101T000000Z
SUMMARY:过去的事件
END:VEVENT
END:VCALENDAR
"""


def test_parse_ics_basic():
    """解析 2 个有效事件，过去的事件被过滤。"""
    date_from = datetime(2026, 7, 1, tzinfo=timezone.utc)
    events = parse_ics(SAMPLE_ICS, date_from=date_from)
    assert len(events) == 2
    assert events[0].title == "项目评审"
    assert events[0].uid == "event-001@test"
    assert events[0].duration_minutes == 60
    assert events[0].location == "会议室A"
    assert events[0].description == "季度评审"
    assert events[1].title == "客户拜访"


def test_parse_ics_date_filter():
    """date_to 过滤掉未来事件。"""
    date_from = datetime(2026, 7, 1, tzinfo=timezone.utc)
    date_to = datetime(2026, 7, 25, 23, 59, tzinfo=timezone.utc)
    events = parse_ics(SAMPLE_ICS, date_from=date_from, date_to=date_to)
    assert len(events) == 1
    assert events[0].title == "项目评审"


def test_parse_ics_no_filter():
    """无过滤，返回全部 3 个事件（按时间排序）。"""
    events = parse_ics(SAMPLE_ICS)
    assert len(events) == 3
    # 排序：过去的事件在最前
    assert events[0].title == "过去的事件"


def test_parse_ics_empty_summary_skipped():
    """无 SUMMARY 的事件被跳过。"""
    ics = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:no-summary@test
DTSTART:20260725T100000Z
END:VEVENT
END:VCALENDAR
"""
    events = parse_ics(ics)
    assert len(events) == 0


def test_parse_ics_all_day_event():
    """全天事件（DATE 类型）转 datetime。"""
    ics = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:all-day@test
DTSTART;VALUE=DATE:20260725
SUMMARY:全天事件
END:VEVENT
END:VCALENDAR
"""
    events = parse_ics(ics)
    assert len(events) == 1
    assert events[0].start.hour == 0
    assert events[0].duration_minutes is None  # 无 DTEND
