import 'package:claudian_planner/application/conversation_message.dart';
import 'package:claudian_planner/application/planner_controller_base.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/chat_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class _FakeController extends PlannerControllerBase {
  _FakeController({this.seedMessages = const []});

  final List<ConversationMessage> seedMessages;

  @override
  PlannerSnapshot get snapshot => PlannerSnapshot.empty();

  @override
  List<ConversationMessage> get messages => seedMessages;

  @override
  bool get isSendingMessage => false;

  @override
  String? get lastImportMessage => null;

  @override
  DateTime Function() get now => () => DateTime(2026, 7, 24, 15);

  @override
  String Function() get timeZone => () => 'Asia/Shanghai';

  @override
  Future<void> refresh() async {}

  @override
  Future<void> submitMessage(String message) async {}

  @override
  Future<void> complete(String id) async {}

  @override
  Future<void> undoLast() async {}

  @override
  Future<void> importCalendar() async {}
}

Widget _wrap(PlannerControllerBase controller) {
  return MaterialApp(home: ChatPage(controller: controller));
}

void main() {
  testWidgets('chat page emphasizes agent conversation instead of calendar import',
      (tester) async {
    await tester.pumpWidget(_wrap(_FakeController()));

    expect(find.text('CATO 计划喵'), findsOneWidget);
    expect(find.text('看板'), findsOneWidget);
    expect(find.text('今天安排'), findsOneWidget);
    expect(find.text('提醒我'), findsOneWidget);
    expect(find.text('导入日历'), findsNothing);
    expect(find.textContaining('明天上午十点项目会'), findsWidgets);
  });

  testWidgets('assistant bubble keeps cat style and checklist text',
      (tester) async {
    final message = ConversationMessage(
      id: 'm1',
      role: ConversationRole.assistant,
      text: '日程任务：\n1. 项目会（明天上午10点）\n\n随时待办：\na. 写周报',
      createdAt: DateTime(2026, 7, 24, 15),
    );

    await tester.pumpWidget(_wrap(_FakeController(seedMessages: [message])));

    expect(find.textContaining('日程任务：'), findsOneWidget);
    expect(find.textContaining('随时待办：'), findsOneWidget);
  });

  testWidgets('assistant avatar uses downloaded cat image without floating text',
      (tester) async {
    final message = ConversationMessage(
      id: 'm1',
      role: ConversationRole.assistant,
      text: '收到',
      createdAt: DateTime(2026, 7, 24, 15),
    );

    await tester.pumpWidget(_wrap(_FakeController(seedMessages: [message])));

    expect(find.text('喵'), findsNothing);
    expect(find.textContaining('收到'), findsOneWidget);

    final avatarImages = tester.widgetList<Image>(find.byType(Image)).where((
      image,
    ) {
      final provider = image.image;
      return provider is AssetImage &&
          provider.assetName == 'assets/images/cato_avatar.png';
    });
    expect(avatarImages, hasLength(1));
  });
}
