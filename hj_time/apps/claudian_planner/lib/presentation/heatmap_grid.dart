import 'package:flutter/material.dart';

import '../api/dtos.dart';
import 'theme.dart';

/// 月视图日历网格（合并热力图）。
///
/// 7 列（周一→周日）× 5-6 行（周）。每格背景色深浅 = 当日完成数。
/// 点击格 → [onSelectDate] 回调；选中格高亮边框。
class HeatmapGrid extends StatelessWidget {
  const HeatmapGrid({
    super.key,
    required this.year,
    required this.month,
    required this.points,
    required this.selectedDay,
    required this.onSelectDate,
  });

  /// 年（如 2026）。
  final int year;

  /// 月（1-12）。
  final int month;

  /// 热力图数据点（覆盖本月每一天）。
  final List<HeatmapPointDto> points;

  /// 当前选中的日期（null = 未选中）。
  final DateTime? selectedDay;

  /// 点击某日回调。
  final ValueChanged<DateTime> onSelectDate;

  static const _weekdayLabels = ['一', '二', '三', '四', '五', '六', '日'];

  @override
  Widget build(BuildContext context) {
    final today = DateTime.now();
    final cells = _buildCells(today);

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(ClaudianRadii.card),
        boxShadow: ClaudianShadows.card,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // 月份标题
          Row(
            children: [
              Text(
                '$year 年 $month 月',
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w800,
                  color: ClaudianColors.textPrimary,
                ),
              ),
              const Spacer(),
              _Legend(),
            ],
          ),
          const SizedBox(height: 12),
          // 星期表头
          Row(
            children: [
              for (final label in _weekdayLabels)
                Expanded(
                  child: Center(
                    child: Text(
                      label,
                      style: const TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: ClaudianColors.textSecondary,
                      ),
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 8),
          // 日历网格
          Wrap(
            spacing: 4,
            runSpacing: 4,
            children: [
              for (final cell in cells)
                SizedBox(
                  width: (MediaQuery.of(context).size.width - 24 - 24 - 6 * 4) / 7,
                  child: AspectRatio(
                    aspectRatio: 1,
                    child: cell.isEmpty
                        ? const SizedBox.shrink()
                        : _DayCell(
                            date: cell.date!,
                            point: cell.point,
                            isToday: cell.isToday,
                            isSelected: cell.isSelected,
                            onTap: () => onSelectDate(cell.date!),
                          ),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }

  /// 构建本月日历单元格（含月初前的空格补齐）。
  List<_Cell> _buildCells(DateTime today) {
    final firstOfMonth = DateTime(year, month, 1);
    // weekday: 周一=1 ... 周日=7；月初前需要的空格数
    final leadingBlanks = firstOfMonth.weekday - 1;
    final daysInMonth = DateTime(year, month + 1, 0).day;

    final pointMap = <String, HeatmapPointDto>{};
    for (final p in points) {
      pointMap[p.date] = p;
    }

    final cells = <_Cell>[];
    for (var i = 0; i < leadingBlanks; i++) {
      cells.add(const _Cell.empty());
    }
    for (var day = 1; day <= daysInMonth; day++) {
      final date = DateTime(year, month, day);
      final key =
          '${year.toString().padLeft(4, '0')}-${month.toString().padLeft(2, '0')}-${day.toString().padLeft(2, '0')}';
      final isToday = date.year == today.year &&
          date.month == today.month &&
          date.day == today.day;
      final isSelected = selectedDay != null &&
          date.year == selectedDay!.year &&
          date.month == selectedDay!.month &&
          date.day == selectedDay!.day;
      cells.add(_Cell(
        date: date,
        point: pointMap[key],
        isToday: isToday,
        isSelected: isSelected,
      ));
    }
    // 补齐到 7 的倍数
    while (cells.length % 7 != 0) {
      cells.add(const _Cell.empty());
    }
    return cells;
  }
}

class _Cell {
  const _Cell({
    required this.date,
    required this.point,
    required this.isToday,
    required this.isSelected,
  });

  const _Cell.empty()
      : date = null,
        point = null,
        isToday = false,
        isSelected = false;

  final DateTime? date;
  final HeatmapPointDto? point;
  final bool isToday;
  final bool isSelected;

  bool get isEmpty => date == null;
}

class _DayCell extends StatelessWidget {
  const _DayCell({
    required this.date,
    required this.point,
    required this.isToday,
    required this.isSelected,
    required this.onTap,
  });

  final DateTime date;
  final HeatmapPointDto? point;
  final bool isToday;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final completed = point?.completed ?? 0;
    final scheduled = point?.scheduled ?? 0;
    final bgColor = _heatColor(completed);
    final textColor = completed >= 5
        ? Colors.white
        : ClaudianColors.textPrimary;

    return GestureDetector(
      onTap: onTap,
      behavior: HitTestBehavior.opaque,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 160),
        decoration: BoxDecoration(
          color: bgColor,
          borderRadius: BorderRadius.circular(8),
          border: isSelected
              ? Border.all(color: ClaudianColors.primary, width: 2)
              : isToday
                  ? Border.all(color: ClaudianColors.primaryLight, width: 1.5)
                  : null,
        ),
        alignment: Alignment.center,
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              '${date.day}',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w700,
                color: textColor,
              ),
            ),
            if (scheduled > 0)
              Padding(
                padding: const EdgeInsets.only(top: 1),
                child: Text(
                  '$completed/$scheduled',
                  style: TextStyle(
                    fontSize: 9,
                    fontWeight: FontWeight.w500,
                    color: completed >= 5
                        ? Colors.white70
                        : ClaudianColors.textSecondary,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  /// 完成数 → 背景色映射。
  Color _heatColor(int completed) {
    if (completed == 0) return const Color(0xFFF5F3FF); // 极浅紫灰
    if (completed <= 2) {
      // 浅紫 opacity 0.4
      return const Color(0xFFDDD6FE); // primaryLight ~ 0.4
    }
    if (completed <= 4) {
      // 中紫 opacity 0.7
      return const Color(0xFFC4B5FD); // primaryLight
    }
    // 5+ 深紫
    return ClaudianColors.primary;
  }
}

/// 热力图图例：少 → 多
class _Legend extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    const samples = [0, 1, 3, 5];
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Text(
          '少',
          style: TextStyle(
            fontSize: 10,
            color: ClaudianColors.textSecondary,
          ),
        ),
        const SizedBox(width: 4),
        for (final s in samples)
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 1),
            child: Container(
              width: 12,
              height: 12,
              decoration: BoxDecoration(
                color: _legendColor(s),
                borderRadius: BorderRadius.circular(3),
              ),
            ),
          ),
        const SizedBox(width: 4),
        const Text(
          '多',
          style: TextStyle(
            fontSize: 10,
            color: ClaudianColors.textSecondary,
          ),
        ),
      ],
    );
  }

  Color _legendColor(int level) {
    switch (level) {
      case 0:
        return const Color(0xFFF5F3FF);
      case 1:
        return const Color(0xFFDDD6FE);
      case 3:
        return const Color(0xFFC4B5FD);
      default:
        return ClaudianColors.primary;
    }
  }
}
