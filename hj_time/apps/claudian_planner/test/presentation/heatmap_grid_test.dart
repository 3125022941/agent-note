import 'package:claudian_planner/api/dtos.dart';
import 'package:claudian_planner/presentation/heatmap_grid.dart';
import 'package:claudian_planner/presentation/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

/// HeatmapGrid 单元测试：
/// - 月份标题与星期表头渲染
/// - 全月日期格渲染（含月初前的空格补齐）
/// - 完成比例 completed/scheduled 文本
/// - 点击格触发 onSelectDate 回调
/// - 完成数 → 背景色映射（0 / 1-2 / 3-4 / 5+）
/// - 选中日加 ClaudianColors.primary 边框
void main() {
  group('HeatmapGrid', () {
    testWidgets('renders month title and weekday headers', (tester) async {
      await _pumpGrid(tester, points: const []);

      expect(find.text('2026 年 8 月'), findsOneWidget);
      for (final label in const ['一', '二', '三', '四', '五', '六', '日']) {
        expect(find.text(label), findsOneWidget, reason: 'weekday $label');
      }
    });

    testWidgets('renders all day numbers for August (31 days)', (tester) async {
      await _pumpGrid(tester, points: const []);

      for (var day = 1; day <= 31; day++) {
        expect(find.text('$day'), findsOneWidget, reason: 'day $day');
      }
    });

    testWidgets('renders completion ratio when scheduled > 0', (tester) async {
      await _pumpGrid(tester, points: const [
        HeatmapPointDto(date: '2026-08-15', completed: 2, scheduled: 3),
      ]);

      expect(find.text('2/3'), findsOneWidget);
    });

    testWidgets('hides ratio when scheduled == 0', (tester) async {
      await _pumpGrid(tester, points: const [
        HeatmapPointDto(date: '2026-08-15', completed: 0, scheduled: 0),
      ]);

      expect(find.text('0/0'), findsNothing);
    });

    testWidgets('fires onSelectDate with correct date on tap', (tester) async {
      DateTime? selected;
      await _pumpGrid(
        tester,
        points: const [],
        onSelectDate: (date) => selected = date,
      );

      await tester.tap(find.text('15'));
      await tester.pump();

      expect(selected, DateTime(2026, 8, 15));
    });

    testWidgets('heat color maps completed count to background', (tester) async {
      await _pumpGrid(tester, points: const [
        HeatmapPointDto(date: '2026-08-01', completed: 0, scheduled: 0),
        HeatmapPointDto(date: '2026-08-02', completed: 1, scheduled: 1),
        HeatmapPointDto(date: '2026-08-03', completed: 3, scheduled: 3),
        HeatmapPointDto(date: '2026-08-04', completed: 5, scheduled: 5),
      ]);

      // 0 → 极浅紫灰
      expect(_dayCellColor(tester, 1), const Color(0xFFF5F3FF));
      // 1-2 → 浅紫
      expect(_dayCellColor(tester, 2), const Color(0xFFDDD6FE));
      // 3-4 → 中紫
      expect(_dayCellColor(tester, 3), const Color(0xFFA78BFA));
      // 5+ → 深紫 (primary)
      expect(_dayCellColor(tester, 4), ClaudianColors.primary);
    });

    testWidgets('selected day has primary border', (tester) async {
      await _pumpGrid(
        tester,
        points: const [],
        selectedDay: DateTime(2026, 8, 15),
      );

      final container = _dayCellContainer(tester, 15);
      final decoration = container.decoration as BoxDecoration;
      expect(decoration.border, isA<Border>());
      final border = decoration.border as Border;
      expect(border.top.color, ClaudianColors.primary);
      expect(border.top.width, 2.0);
    });

    testWidgets('renders legend with 少 / 多 labels', (tester) async {
      await _pumpGrid(tester, points: const []);

      expect(find.text('少'), findsOneWidget);
      expect(find.text('多'), findsOneWidget);
    });
  });
}

/// 辅助：pump HeatmapGrid，包裹在 MaterialApp + Scaffold + SingleChildScrollView 中，
/// 确保 MediaQuery 可用且全月网格可见。
Future<void> _pumpGrid(
  WidgetTester tester, {
  required List<HeatmapPointDto> points,
  DateTime? selectedDay,
  ValueChanged<DateTime>? onSelectDate,
}) async {
  await tester.pumpWidget(
    MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: HeatmapGrid(
            year: 2026,
            month: 8,
            points: points,
            selectedDay: selectedDay,
            onSelectDate: onSelectDate ?? (_) {},
          ),
        ),
      ),
    ),
  );
  await tester.pump();
}

/// 查找某日格子的背景色。
Color? _dayCellColor(WidgetTester tester, int day) {
  final container = _dayCellContainer(tester, day);
  final decoration = container.decoration;
  if (decoration is BoxDecoration) return decoration.color;
  return null;
}

/// 查找某日对应的 AnimatedContainer。
AnimatedContainer _dayCellContainer(WidgetTester tester, int day) {
  final textFinder = find.text('$day');
  final containers = tester.widgetList<AnimatedContainer>(
    find.ancestor(of: textFinder, matching: find.byType(AnimatedContainer)),
  );
  return containers.first;
}
