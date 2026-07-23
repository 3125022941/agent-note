import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final parser = DraftParser();
  final now = DateTime(2026, 7, 23, 9); // Thursday.

  DraftReady ready(String text) =>
      parser.parse(text, now, 'Asia/Shanghai') as DraftReady;

  test('parses tomorrow afternoon Chinese hour', () {
    final item = ready('明天下午三点买药').item;

    expect(item.type, ItemType.calendar);
    expect(item.title, '买药');
    expect(item.scheduledAt, DateTime(2026, 7, 24, 15));
    expect(item.timeZone, 'Asia/Shanghai');
  });

  test('parses tonight numeric hour as evening', () {
    final item = ready('今晚 8 点健身').item;

    expect(item.type, ItemType.calendar);
    expect(item.title, '健身');
    expect(item.scheduledAt, DateTime(2026, 7, 23, 20));
  });

  test('parses next Monday with numeric hour', () {
    final item = ready('下周一 10 点开会').item;

    expect(item.type, ItemType.calendar);
    expect(item.title, '开会');
    expect(item.scheduledAt, DateTime(2026, 7, 27, 10));
  });

  test('parses remember phrase as memo', () {
    final item = ready('帮我记一下护照在抽屉里').item;

    expect(item.type, ItemType.memo);
    expect(item.title, '护照在抽屉里');
    expect(item.scheduledAt, isNull);
  });

  test('defaults short plain text to todo', () {
    final item = ready('买菜').item;

    expect(item.type, ItemType.todo);
    expect(item.title, '买菜');
    expect(item.scheduledAt, isNull);
  });

  test('asks for concrete time when reminder date has no hour', () {
    final result = parser.parse('提醒我明天交房租', now, 'Asia/Shanghai');

    expect(result, isA<NeedsClarification>());
    expect((result as NeedsClarification).question, contains('具体时间'));
  });

  test('asks for concrete hour when morning has no hour', () {
    final result = parser.parse('明天上午开会', now, 'Asia/Shanghai');

    expect(result, isA<NeedsClarification>());
    expect((result as NeedsClarification).question, contains('几点'));
  });

  test('keeps vague tomorrow afternoon message as actionable todo', () {
    final result = parser.parse('明天下午我要浇花', now, 'Asia/Shanghai');

    expect(result, isA<DraftReady>());
    final item = (result as DraftReady).item;
    expect(item.type, ItemType.todo);
    expect(item.title, '明天下午浇花');
    expect(item.scheduledAt, isNull);
  });
}
