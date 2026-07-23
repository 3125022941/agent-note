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

    return const NeedsClarification('请告诉我提醒的具体日期和时间。');
  }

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
