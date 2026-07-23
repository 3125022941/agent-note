import 'dart:io';

import '../calendar/calendar_connector.dart';
import '../calendar/calendar_event.dart';

class IcsCalendarConnector implements CalendarConnector {
  IcsCalendarConnector({required this.file, this.sourceId = 'system-calendar'});

  final File file;

  @override
  final String sourceId;

  @override
  Future<List<CalendarEvent>> events({
    required DateTime from,
    required DateTime to,
  }) async {
    if (!await file.exists()) {
      throw CalendarConnectorException('找不到日历文件：${file.path}');
    }
    final text = await file.readAsString();
    final blocks = _eventBlocks(_unfold(text));
    final parsed = <CalendarEvent>[];
    for (final block in blocks) {
      final event = _parseEvent(block);
      if (event == null) continue;
      if (!event.startsAt.isBefore(from) && !event.startsAt.isAfter(to)) {
        parsed.add(event);
      }
    }
    return parsed;
  }

  String _unfold(String text) => text.replaceAll(RegExp(r'\r?\n[ \t]'), '');

  List<List<String>> _eventBlocks(String text) {
    final blocks = <List<String>>[];
    List<String>? current;
    for (final raw in text.split(RegExp(r'\r?\n'))) {
      final line = raw.trimRight();
      if (line == 'BEGIN:VEVENT') {
        current = <String>[];
      } else if (line == 'END:VEVENT') {
        if (current != null) blocks.add(current);
        current = null;
      } else if (current != null) {
        current.add(line);
      }
    }
    return blocks;
  }

  CalendarEvent? _parseEvent(List<String> lines) {
    final values = <String, String>{};
    for (final line in lines) {
      final colon = line.indexOf(':');
      if (colon == -1) continue;
      final key = line.substring(0, colon).split(';').first;
      values[key] = line.substring(colon + 1);
    }
    final uid = values['UID'];
    final summary = values['SUMMARY'];
    final startText = values['DTSTART'];
    if (uid == null || summary == null || startText == null) return null;
    final startsAt = _parseDate(startText);
    final endText = values['DTEND'];
    return CalendarEvent(
      id: uid,
      title: _unescape(summary),
      startsAt: startsAt,
      endsAt: endText == null ? null : _parseDate(endText),
      timeZone: startText.endsWith('Z') ? 'UTC' : 'local',
    );
  }

  DateTime _parseDate(String value) {
    if (RegExp(r'^\d{8}$').hasMatch(value)) {
      return DateTime(
        int.parse(value.substring(0, 4)),
        int.parse(value.substring(4, 6)),
        int.parse(value.substring(6, 8)),
      );
    }
    final utc = value.endsWith('Z');
    final clean = utc ? value.substring(0, value.length - 1) : value;
    final year = int.parse(clean.substring(0, 4));
    final month = int.parse(clean.substring(4, 6));
    final day = int.parse(clean.substring(6, 8));
    final hour = int.parse(clean.substring(9, 11));
    final minute = int.parse(clean.substring(11, 13));
    final second = int.parse(clean.substring(13, 15));
    return utc
        ? DateTime.utc(year, month, day, hour, minute, second)
        : DateTime(year, month, day, hour, minute, second);
  }

  String _unescape(String value) => value
      .replaceAll(r'\n', '\n')
      .replaceAll(r'\,', ',')
      .replaceAll(r'\;', ';')
      .replaceAll(r'\\', r'\');
}
