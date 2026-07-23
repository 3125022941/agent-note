import 'dart:io';

import 'package:claudian_planner/data/ics_calendar_connector.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('parses VEVENT records in the requested range', () async {
    final dir = await Directory.systemTemp.createTemp('claudian_ics_test');
    addTearDown(() => dir.delete(recursive: true));
    final file = File('${dir.path}/calendar.ics');
    await file.writeAsString('''
BEGIN:VCALENDAR
BEGIN:VEVENT
UID:event-1
SUMMARY:设计评审
DTSTART:20260724T020000Z
DTEND:20260724T030000Z
END:VEVENT
BEGIN:VEVENT
UID:event-2
SUMMARY:范围外会议
DTSTART:20260924T020000Z
DTEND:20260924T030000Z
END:VEVENT
END:VCALENDAR
''');

    final connector = IcsCalendarConnector(file: file);
    final events = await connector.events(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    expect(events, hasLength(1));
    expect(events.single.id, 'event-1');
    expect(events.single.title, '设计评审');
    expect(events.single.startsAt, DateTime.utc(2026, 7, 24, 2));
    expect(events.single.endsAt, DateTime.utc(2026, 7, 24, 3));
    expect(events.single.timeZone, 'UTC');
  });

  test('uses DTSTART as an all-day local midnight when date-only', () async {
    final dir = await Directory.systemTemp.createTemp('claudian_ics_date_test');
    addTearDown(() => dir.delete(recursive: true));
    final file = File('${dir.path}/calendar.ics');
    await file.writeAsString('''
BEGIN:VCALENDAR
BEGIN:VEVENT
UID:day-1
SUMMARY:全天事项
DTSTART;VALUE=DATE:20260725
END:VEVENT
END:VCALENDAR
''');

    final connector = IcsCalendarConnector(file: file);
    final events = await connector.events(
      from: DateTime.utc(2026, 7, 23),
      to: DateTime.utc(2026, 8, 22),
    );

    expect(events.single.startsAt, DateTime(2026, 7, 25));
    expect(events.single.endsAt, isNull);
    expect(events.single.timeZone, 'local');
  });
}
