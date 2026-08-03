import 'package:claudian_planner/api/dtos.dart' as api;
import 'package:claudian_planner/application/conversation_message.dart';
import 'package:claudian_planner/application/planner_controller_base.dart';
import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/domain/planner_repository.dart';
import 'package:claudian_planner/presentation/board_page.dart';
import 'package:claudian_planner/presentation/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

/// 看板视图模式切换测试（C6）：
/// - 默认今日模式，渲染 4 个分区
/// - 点击「周」→ 切换周视图，渲染 7 天 section
/// - 点击「月」→ 切换月视图，渲染热力图网格
/// - 周模式按日分组 items
void main() {
  group('BoardPage view modes', () {
    testWidgets('default view is today with four sections', (tester) async {
      final controller = _FakeController(now: DateTime(2026, 8, 5, 10));
      await _pumpBoard(tester, controller);

      expect(_chipSelected(tester, '今日'), isTrue);
      expect(find.textContaining('今日 ·'), findsOneWidget);
      expect(find.textContaining('即将到来 ·'), findsOneWidget);
      expect(find.textContaining('待办 ·'), findsOneWidget);
      expect(find.textContaining('已完成 ·'), findsOneWidget);
    });

    testWidgets('tapping 周 switches to week view with 7 day sections', (tester) async {
      // 2026-08-05 是周三 → 本周 8/3(周一) ~ 8/9(周日)
      final now = DateTime(2026, 8, 5, 10);
      final weekStart = DateTime(2026, 8, 3); // 周一
      final controller = _FakeController(now: now);
      controller.weekItemsValue = [
        _makeItem('周一站会', scheduledAt: weekStart.add(const Duration(hours: 9))),
        _makeItem('周三健身', scheduledAt: now),
      ];

      await _pumpBoard(tester, controller);

      await tester.tap(find.text('周'));
      await tester.pumpAndSettle();

      expect(controller.refreshWeekCalled, isTrue);
      expect(controller.lastSetBoardViewMode, 1);
      expect(_chipSelected(tester, '周'), isTrue);
      // 7 天 section 标题
      expect(find.textContaining('周一 · 8/3'), findsOneWidget);
      expect(find.textContaining('周二 · 8/4'), findsOneWidget);
      expect(find.textContaining('周三 · 今天'), findsOneWidget);
      expect(find.textContaining('周四 · 8/6'), findsOneWidget);
      expect(find.textContaining('周五 · 8/7'), findsOneWidget);
      expect(find.textContaining('周六 · 8/8'), findsOneWidget);
      expect(find.textContaining('周日 · 8/9'), findsOneWidget);
      // items 落在正确日期
      expect(find.text('周一站会'), findsOneWidget);
      expect(find.text('周三健身'), findsOneWidget);
    });

    testWidgets('week mode groups items by day with counts', (tester) async {
      final now = DateTime(2026, 8, 5, 10); // 周三
      final monday = DateTime(2026, 8, 3);
      final controller = _FakeController(now: now);
      controller.weekItemsValue = [
        _makeItem('A', scheduledAt: monday),
        _makeItem('B', scheduledAt: monday.add(const Duration(hours: 2))),
        _makeItem('C', scheduledAt: monday.add(const Duration(days: 1))),
      ];

      await _pumpBoard(tester, controller);

      await tester.tap(find.text('周'));
      await tester.pumpAndSettle();

      // 周一 2 项，周二 1 项，其余 0 项
      expect(find.text('周一 · 8/3 · 2 项'), findsOneWidget);
      expect(find.text('周二 · 8/4 · 1 项'), findsOneWidget);
      expect(find.text('周三 · 今天 · 0 项'), findsOneWidget);
    });

    testWidgets('tapping 月 switches to month view with heatmap grid', (tester) async {
      final now = DateTime(2026, 8, 5, 10);
      final controller = _FakeController(now: now);
      controller.heatmapValue = [
        const api.HeatmapPointDto(date: '2026-08-01', completed: 2, scheduled: 3),
        const api.HeatmapPointDto(date: '2026-08-15', completed: 5, scheduled: 5),
      ];

      await _pumpBoard(tester, controller);

      await tester.tap(find.text('月'));
      await tester.pumpAndSettle();

      expect(controller.refreshMonthCalled, isTrue);
      expect(controller.lastSetBoardViewMode, 2);
      expect(_chipSelected(tester, '月'), isTrue);
      // 热力图网格标题
      expect(find.text('2026 年 8 月'), findsOneWidget);
      // 完成比例
      expect(find.text('2/3'), findsOneWidget);
      expect(find.text('5/5'), findsOneWidget);
    });

    testWidgets('tapping 今日 after week returns to today view', (tester) async {
      final controller = _FakeController(now: DateTime(2026, 8, 5, 10));
      await _pumpBoard(tester, controller);

      // 先切到周
      await tester.tap(find.text('周'));
      await tester.pumpAndSettle();
      expect(_chipSelected(tester, '周'), isTrue);

      // 再切回今日
      await tester.tap(find.text('今日'));
      await tester.pumpAndSettle();

      expect(controller.refreshCalled, isTrue);
      expect(_chipSelected(tester, '今日'), isTrue);
      // 今日模式的 4 分区又出现
      expect(find.textContaining('待办 ·'), findsOneWidget);
    });
  });
}

// ---------- helpers ----------

/// pump BoardPage，设置较大视口确保所有 section 可见。
Future<void> _pumpBoard(
  WidgetTester tester,
  _FakeController controller,
) async {
  tester.view.physicalSize = const Size(800, 2400);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
  await tester.pumpWidget(MaterialApp(home: BoardPage(controller: controller)));
  await tester.pump();
}

/// 判断某个视图切换 chip 是否选中（选中时背景 = ClaudianColors.primary）。
bool _chipSelected(WidgetTester tester, String label) {
  final containers = tester.widgetList<AnimatedContainer>(
    find.ancestor(of: find.text(label), matching: find.byType(AnimatedContainer)),
  );
  return containers.any((c) {
    final decoration = c.decoration;
    return decoration is BoxDecoration &&
        decoration.color == ClaudianColors.primary;
  });
}

PlannerItem _makeItem(String title, {required DateTime scheduledAt}) {
  return PlannerItem(
    id: 'item-$title',
    type: ItemType.calendar,
    title: title,
    scheduledAt: scheduledAt,
    duration: const Duration(hours: 1),
    timeZone: 'Asia/Shanghai',
    priority: null,
    recurrence: null,
    status: ItemStatus.open,
    tags: const [],
    createdAt: scheduledAt,
    updatedAt: scheduledAt,
    sourceConversationId: null,
  );
}

// ---------- Fake Controller ----------

class _FakeController extends PlannerControllerBase {
  _FakeController({required DateTime now}) : _nowValue = now;

  final DateTime _nowValue;

  // 可变测试数据
  List<PlannerItem> weekItemsValue = const [];
  List<PlannerItem> monthItemsValue = const [];
  List<api.HeatmapPointDto> heatmapValue = const [];
  Map<String, List<PlannerItem>> monthDayItemsValue = const {};
  DateTime? selectedMonthDayValue;

  // 调用追踪
  bool refreshCalled = false;
  bool refreshWeekCalled = false;
  bool refreshMonthCalled = false;
  int? lastSetBoardViewMode;
  int _boardViewMode = 0;

  @override
  PlannerSnapshot get snapshot => PlannerSnapshot.empty().copyWith(items: const []);
  @override
  List<ConversationMessage> get messages => const [];
  @override
  bool get isSendingMessage => false;
  @override
  String? get lastImportMessage => null;
  @override
  DateTime Function() get now => () => _nowValue;
  @override
  String Function() get timeZone => () => 'Asia/Shanghai';
  @override
  Future<void> refresh() async => refreshCalled = true;
  @override
  Future<void> submitMessage(String message) async {}
  @override
  Future<void> complete(String id) async {}
  @override
  Future<void> undoLast() async {}
  @override
  Future<void> importCalendar() async {}

  @override
  List<PlannerItem> get weekItems => weekItemsValue;
  @override
  Future<void> refreshWeek() async => refreshWeekCalled = true;

  @override
  List<PlannerItem> get monthItems => monthItemsValue;
  @override
  List<api.HeatmapPointDto> get heatmap => heatmapValue;
  @override
  Map<String, List<PlannerItem>> get monthDayItems => monthDayItemsValue;
  @override
  DateTime? get selectedMonthDay => selectedMonthDayValue;
  @override
  Future<void> refreshMonth() async => refreshMonthCalled = true;
  @override
  Future<void> loadDayItems(DateTime date) async {}

  @override
  int get boardViewMode => _boardViewMode;
  @override
  set boardViewMode(int v) {
    _boardViewMode = v;
    lastSetBoardViewMode = v;
  }
}
