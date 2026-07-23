import 'package:claudian_planner/application/draft_parser.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final parser = DraftParser();

  test('parses a dated task into a draft with concrete local time', () {
    final result = parser.parse(
      '明晚 8 点健身',
      DateTime(2026, 7, 23, 9),
      'Asia/Shanghai',
    );

    expect(result, isA<DraftReady>());
    final draft = result as DraftReady;
    expect(draft.item.scheduledAt, DateTime(2026, 7, 24, 20));
    expect(draft.item.timeZone, 'Asia/Shanghai');
    expect(draft.item.title, '健身');
  });

  test('asks instead of guessing when a reminder time is absent', () {
    expect(
      parser.parse('提醒我续费', DateTime(2026, 7, 23), 'Asia/Shanghai'),
      const NeedsClarification('请告诉我提醒的具体日期和时间。'),
    );
  });
}
