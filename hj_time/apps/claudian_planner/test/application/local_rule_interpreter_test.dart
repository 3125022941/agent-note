import 'package:claudian_planner/application/draft_parser.dart';
import 'package:claudian_planner/application/local_rule_interpreter.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late LocalRuleInterpreter interpreter;
  final now = DateTime(2026, 7, 23, 9);

  setUp(() {
    interpreter = LocalRuleInterpreter(parser: DraftParser());
  });

  test('returns conversational reply with draft for parsed schedule', () async {
    final result = await interpreter.interpret(
      userText: '明天下午三点买药',
      now: now,
      timeZone: 'Asia/Shanghai',
    );

    expect(result.draft, isNotNull);
    expect(result.draft!.item.type, ItemType.calendar);
    expect(result.assistantText, contains('我理解为'));
    expect(result.assistantText, contains('买药'));
    expect(result.assistantText, contains('请确认'));
  });

  test('returns clarification as assistant reply without draft', () async {
    final result = await interpreter.interpret(
      userText: '提醒我明天交房租',
      now: now,
      timeZone: 'Asia/Shanghai',
    );

    expect(result.draft, isNull);
    expect(result.assistantText, contains('具体时间'));
  });
}
