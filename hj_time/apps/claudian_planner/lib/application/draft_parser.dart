import '../domain/item.dart';

sealed class DraftParseResult {
  const DraftParseResult();
}

class DraftReady extends DraftParseResult {
  const DraftReady(this.item);
  final PlannerItem item;
}

class NeedsClarification extends DraftParseResult {
  const NeedsClarification(this.question);
  final String question;

  @override
  bool operator ==(Object other) =>
      other is NeedsClarification && other.question == question;

  @override
  int get hashCode => question.hashCode;
}

class DraftParser {
  DraftParseResult parse(String message, DateTime now, String timeZone) {
    final text = message.trim();
    if (text.startsWith('待办：') || text.startsWith('待办:')) {
      return DraftReady(
        _item(text.substring(3).trim(), ItemType.todo, null, null, now),
      );
    }
    if (text.startsWith('备忘：') || text.startsWith('备忘:')) {
      return DraftReady(
        _item(text.substring(3).trim(), ItemType.memo, null, null, now),
      );
    }

    final tomorrow = RegExp(
      r'^明(?:天|晚)\s*(\d{1,2})\s*点\s*(.*)$',
    ).firstMatch(text);
    if (tomorrow != null) {
      final parsedHour = int.parse(tomorrow.group(1)!);
      final hour = text.startsWith('明晚') && parsedHour < 12
          ? parsedHour + 12
          : parsedHour;
      final title = tomorrow.group(2)!.trim();
      if (hour > 23 || title.isEmpty) {
        return const NeedsClarification('请告诉我事项的完整时间和内容。');
      }
      final date = DateTime(
        now.year,
        now.month,
        now.day,
      ).add(const Duration(days: 1));
      return DraftReady(
        _item(
          title,
          ItemType.calendar,
          DateTime(date.year, date.month, date.day, hour),
          timeZone,
          now,
        ),
      );
    }

    final dated = RegExp(
      r'^(\d{4})-(\d{2})-(\d{2})\s+(\d{1,2}):(\d{2})\s+(.+)$',
    ).firstMatch(text);
    if (dated != null) {
      final year = int.parse(dated.group(1)!);
      final month = int.parse(dated.group(2)!);
      final day = int.parse(dated.group(3)!);
      final hour = int.parse(dated.group(4)!);
      final minute = int.parse(dated.group(5)!);
      if (hour > 23 || minute > 59) {
        return const NeedsClarification('请告诉我事项的完整时间和内容。');
      }
      return DraftReady(
        _item(
          dated.group(6)!.trim(),
          ItemType.calendar,
          DateTime(year, month, day, hour, minute),
          timeZone,
          now,
        ),
      );
    }

    final remember = RegExp(r'^(?:帮我)?记一下(.+)$').firstMatch(text);
    if (remember != null) {
      final title = remember.group(1)!.trim();
      if (title.isNotEmpty) {
        return DraftReady(_item(title, ItemType.memo, null, null, now));
      }
    }

    final tomorrowPeriod = RegExp(
      r'^明天(上午|下午|晚上)?([一二两三四五六七八九十]{1,2}|\d{1,2})点?(.+)$',
    ).firstMatch(text);
    if (tomorrowPeriod != null) {
      final period = tomorrowPeriod.group(1) ?? '';
      final parsedHour = _parseChineseHour(tomorrowPeriod.group(2)!);
      final title = tomorrowPeriod.group(3)!.trim();
      if (parsedHour != null && title.isNotEmpty) {
        final hour = _applyPeriod(period, parsedHour);
        if (hour <= 23) {
          final date = _dateOnly(now).add(const Duration(days: 1));
          return DraftReady(
            _item(
              title,
              ItemType.calendar,
              DateTime(date.year, date.month, date.day, hour),
              timeZone,
              now,
            ),
          );
        }
      }
    }

    final tonight = RegExp(
      r'^今晚\s*([一二两三四五六七八九十]{1,2}|\d{1,2})\s*点\s*(.+)$',
    ).firstMatch(text);
    if (tonight != null) {
      final parsedHour = _parseChineseHour(tonight.group(1)!);
      final title = tonight.group(2)!.trim();
      if (parsedHour != null && title.isNotEmpty) {
        final hour = _applyPeriod('今晚', parsedHour);
        if (hour <= 23) {
          return DraftReady(
            _item(
              title,
              ItemType.calendar,
              DateTime(now.year, now.month, now.day, hour),
              timeZone,
              now,
            ),
          );
        }
      }
    }

    final nextWeek = RegExp(
      r'^下周([一二三四五六日天])\s*([一二两三四五六七八九十]{1,2}|\d{1,2})\s*点\s*(.+)$',
    ).firstMatch(text);
    if (nextWeek != null) {
      final targetWeekday = _weekdayIndex(nextWeek.group(1)!)!;
      final parsedHour = _parseChineseHour(nextWeek.group(2)!);
      final title = nextWeek.group(3)!.trim();
      if (parsedHour != null && title.isNotEmpty) {
        final daysUntil = (targetWeekday - now.weekday + 7) % 7;
        final date = _dateOnly(
          now,
        ).add(Duration(days: daysUntil == 0 ? 7 : daysUntil));
        return DraftReady(
          _item(
            title,
            ItemType.calendar,
            DateTime(date.year, date.month, date.day, parsedHour),
            timeZone,
            now,
          ),
        );
      }
    }

    final vagueTomorrowPeriod = RegExp(
      r'^明天(上午|下午|晚上)\s*(?:我(?:要|想)|想|要)\s*(.+)$',
    ).firstMatch(text);
    if (vagueTomorrowPeriod != null) {
      final period = vagueTomorrowPeriod.group(1)!;
      final action = vagueTomorrowPeriod.group(2)!.trim();
      if (action.isNotEmpty) {
        return DraftReady(
          _item('明天$period$action', ItemType.todo, null, null, now),
        );
      }
    }

    if (RegExp(r'^明天(?:上午|下午|晚上).+').hasMatch(text)) {
      return const NeedsClarification('请告诉我是几点，例如“明天上午 9 点开会”。');
    }

    if (RegExp(r'^提醒我明天.+').hasMatch(text)) {
      return const NeedsClarification('请告诉我提醒的具体时间，例如“明天 9 点提醒我交房租”。');
    }

    if (RegExp(r'^提醒我?.+').hasMatch(text)) {
      return const NeedsClarification('请告诉我提醒的具体日期和时间。');
    }

    if (!text.contains(' ') && text.length <= 20) {
      return DraftReady(_item(text, ItemType.todo, null, null, now));
    }

    return const NeedsClarification('请告诉我提醒的具体日期和时间。');
  }

  int? _parseChineseHour(String raw) {
    final normalized = raw.trim();
    final numeric = RegExp(r'^\d{1,2}$').firstMatch(normalized);
    if (numeric != null) return int.parse(normalized);
    const map = {
      '零': 0,
      '一': 1,
      '二': 2,
      '两': 2,
      '三': 3,
      '四': 4,
      '五': 5,
      '六': 6,
      '七': 7,
      '八': 8,
      '九': 9,
      '十': 10,
      '十一': 11,
      '十二': 12,
    };
    return map[normalized];
  }

  int _applyPeriod(String period, int hour) {
    if ((period == '下午' || period == '晚上' || period == '今晚') && hour < 12) {
      return hour + 12;
    }
    return hour;
  }

  DateTime _dateOnly(DateTime value) =>
      DateTime(value.year, value.month, value.day);

  int? _weekdayIndex(String chinese) => const {
    '一': DateTime.monday,
    '二': DateTime.tuesday,
    '三': DateTime.wednesday,
    '四': DateTime.thursday,
    '五': DateTime.friday,
    '六': DateTime.saturday,
    '日': DateTime.sunday,
    '天': DateTime.sunday,
  }[chinese];

  PlannerItem _item(
    String title,
    ItemType type,
    DateTime? scheduledAt,
    String? timeZone,
    DateTime now,
  ) => PlannerItem(
    id: 'draft-${now.microsecondsSinceEpoch}-${title.hashCode}',
    type: type,
    title: title,
    scheduledAt: scheduledAt,
    duration: null,
    timeZone: timeZone,
    priority: null,
    recurrence: null,
    status: ItemStatus.open,
    tags: const [],
    createdAt: now,
    updatedAt: now,
    sourceConversationId: null,
  );
}
