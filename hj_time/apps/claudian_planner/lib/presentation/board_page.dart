import 'package:flutter/material.dart';

import '../application/planner_controller_base.dart';
import '../domain/item.dart';
import 'theme.dart';

class BoardPage extends StatelessWidget {
  const BoardPage({super.key, required this.controller});
  final PlannerControllerBase controller;

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: controller,
    builder: (context, _) {
      final snapshot = controller.snapshot;
      final now = controller.now();
      return _BoardView(items: snapshot.items, now: now, onComplete: controller.complete);
    },
  );
}

class _BoardView extends StatefulWidget {
  const _BoardView({required this.items, required this.now, required this.onComplete});

  final List<PlannerItem> items;
  final DateTime now;
  final void Function(String itemId) onComplete;

  @override
  State<_BoardView> createState() => _BoardViewState();
}

class _BoardViewState extends State<_BoardView> {
  /// null = 全部
  String? _filter;

  @override
  Widget build(BuildContext context) {
    final sections = _computeSections(widget.items, widget.now);
    final visibleSections = sections
        .where((s) => _filter == null || s.id == _filter)
        .toList();

    return Scaffold(
      backgroundColor: ClaudianColors.background,
      body: Stack(
        children: [
          // 顶部淡紫渐变背景
          Positioned(
            top: 0,
            left: 0,
            right: 0,
            height: 240,
            child: const DecoratedBox(decoration: BoxDecoration(gradient: ClaudianGradients.pageHeader)),
          ),
          SafeArea(
            bottom: false,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _Header(now: widget.now),
                _FilterChips(
                  selected: _filter,
                  onChanged: (next) => setState(() => _filter = next),
                ),
                Expanded(
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(16, 4, 16, 80),
                    children: [
                      for (final section in visibleSections)
                        _Section(
                          section: section,
                          onComplete: widget.onComplete,
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

// ---------- 分区计算 ----------

class _SectionData {
  const _SectionData({
    required this.id,
    required this.title,
    required this.barColor,
    required this.items,
    required this.emptyEmoji,
    required this.emptyTitle,
    required this.emptyHint,
  });

  final String id; // 用于过滤
  final String title;
  final Color barColor;
  final List<PlannerItem> items;
  final String emptyEmoji;
  final String emptyTitle;
  final String emptyHint;
}

List<_SectionData> _computeSections(List<PlannerItem> items, DateTime now) {
  final todayStart = DateTime(now.year, now.month, now.day);
  final todayEnd = todayStart.add(const Duration(days: 1));
  final upcomingEnd = todayStart.add(const Duration(days: 7));

  final today = <PlannerItem>[];
  final upcoming = <PlannerItem>[];
  final inbox = <PlannerItem>[];
  final completed = <PlannerItem>[];

  for (final item in items) {
    if (item.status == ItemStatus.completed) {
      completed.add(item);
      continue;
    }
    // status == open
    final scheduled = item.scheduledAt;
    if (scheduled == null) {
      inbox.add(item);
    } else if (!scheduled.isBefore(todayStart) && scheduled.isBefore(todayEnd)) {
      today.add(item);
    } else if (scheduled.isBefore(upcomingEnd)) {
      upcoming.add(item);
    }
    // 早于今天或晚于 7 天的 open 项不显示在分区里（罕见，避免 UI 噪音）
  }

  return [
    _SectionData(
      id: 'today',
      title: '今日',
      barColor: ClaudianColors.todayBar,
      items: today,
      emptyEmoji: '🌸',
      emptyTitle: '今天还没有计划',
      emptyHint: '去对话页告诉我你想做什么吧～',
    ),
    _SectionData(
      id: 'upcoming',
      title: '即将到来',
      barColor: ClaudianColors.upcomingBar,
      items: upcoming,
      emptyEmoji: '📅',
      emptyTitle: '近 7 天很轻松',
      emptyHint: '继续保持节奏～',
    ),
    _SectionData(
      id: 'inbox',
      title: '待办',
      barColor: ClaudianColors.todoBar,
      items: inbox,
      emptyEmoji: '📝',
      emptyTitle: '没有待办事项',
      emptyHint: '想到什么随时告诉我～',
    ),
    _SectionData(
      id: 'completed',
      title: '已完成',
      barColor: ClaudianColors.completedBar,
      items: completed,
      emptyEmoji: '✨',
      emptyTitle: '还没完成任何事',
      emptyHint: '小嫩芽在等你的第一份成就～',
    ),
  ];
}

// ---------- Header ----------

class _Header extends StatelessWidget {
  const _Header({required this.now});
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final weekday = const ['一', '二', '三', '四', '五', '六', '日'][now.weekday - 1];
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 8),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${now.month} 月 ${now.day} 日 · 周$weekday',
                  style: const TextStyle(
                    fontSize: 13,
                    color: ClaudianColors.textSecondary,
                  ),
                ),
                const SizedBox(height: 4),
                const Text(
                  '今天 🌸',
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.w800,
                    color: ClaudianColors.textPrimary,
                  ),
                ),
              ],
            ),
          ),
          Container(
            width: 44,
            height: 44,
            alignment: Alignment.center,
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              gradient: ClaudianGradients.primaryButton,
            ),
            child: const Text('🌱', style: TextStyle(fontSize: 22)),
          ),
        ],
      ),
    );
  }
}

// ---------- Filter Chips ----------

class _FilterChips extends StatelessWidget {
  const _FilterChips({required this.selected, required this.onChanged});

  final String? selected;
  final ValueChanged<String?> onChanged;

  static const _options = <(String?, String)>[
    (null, '全部'),
    ('today', '日程'),
    ('inbox', '待办'),
    ('completed', '已完成'),
  ];

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 40,
      child: ListView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: 16),
        children: [
          for (final (id, label) in _options)
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: _FilterChip(
                label: label,
                selected: selected == id,
                onTap: () => onChanged(id),
              ),
            ),
        ],
      ),
    );
  }
}

class _FilterChip extends StatelessWidget {
  const _FilterChip({required this.label, required this.selected, required this.onTap});

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(999),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 180),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
          decoration: BoxDecoration(
            color: selected ? ClaudianColors.primary : ClaudianColors.primaryUltraLight,
            borderRadius: BorderRadius.circular(999),
          ),
          child: Center(
            child: Text(
              label,
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w600,
                color: selected ? Colors.white : ClaudianColors.primary,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

// ---------- Section ----------

class _Section extends StatelessWidget {
  const _Section({required this.section, required this.onComplete});

  final _SectionData section;
  final void Function(String itemId) onComplete;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Row(
              children: [
                Container(
                  width: 3,
                  height: 14,
                  margin: const EdgeInsets.only(right: 8),
                  decoration: BoxDecoration(
                    color: section.barColor,
                    borderRadius: BorderRadius.circular(999),
                  ),
                ),
                Text(
                  '${section.title} · ${section.items.length} 项',
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: ClaudianColors.textPrimary,
                  ),
                ),
              ],
            ),
          ),
          if (section.items.isEmpty)
            _EmptyState(
              emoji: section.emptyEmoji,
              title: section.emptyTitle,
              hint: section.emptyHint,
            )
          else
            for (final item in section.items)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: _PlannerCard(
                  item: item,
                  barColor: section.barColor,
                  onComplete: onComplete,
                ),
              ),
        ],
      ),
    );
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({required this.emoji, required this.title, required this.hint});

  final String emoji;
  final String title;
  final String hint;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(ClaudianRadii.card),
        boxShadow: ClaudianShadows.card,
      ),
      child: Column(
        children: [
          Text(emoji, style: const TextStyle(fontSize: 40)),
          const SizedBox(height: 8),
          Text(
            title,
            style: const TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w700,
              color: ClaudianColors.primary,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            hint,
            style: const TextStyle(
              fontSize: 11,
              color: ClaudianColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }
}

// ---------- Card ----------

class _PlannerCard extends StatelessWidget {
  const _PlannerCard({
    required this.item,
    required this.barColor,
    required this.onComplete,
  });

  final PlannerItem item;
  final Color barColor;
  final void Function(String itemId) onComplete;

  @override
  Widget build(BuildContext context) {
    final isCompleted = item.status == ItemStatus.completed;
    final canComplete = !isCompleted && !item.isReadOnly;

    return Container(
      padding: const EdgeInsets.fromLTRB(12, 12, 12, 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(ClaudianRadii.card),
        boxShadow: ClaudianShadows.card,
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          // 左侧色条
          Container(
            width: 3,
            height: 40,
            margin: const EdgeInsets.only(right: 10),
            decoration: BoxDecoration(
              color: barColor,
              borderRadius: BorderRadius.circular(999),
            ),
          ),
          // 图标容器
          Container(
            width: 40,
            height: 40,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: _iconBgColor(),
              borderRadius: BorderRadius.circular(ClaudianRadii.icon),
            ),
            child: Text(_emoji(), style: const TextStyle(fontSize: 20)),
          ),
          const SizedBox(width: 10),
          // 中间标题 + 副标题
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item.title,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: ClaudianColors.textPrimary,
                    decoration: item.externalRemovedAt != null
                        ? TextDecoration.lineThrough
                        : null,
                  ),
                ),
                const SizedBox(height: 4),
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    if (item.scheduledAt != null)
                      Text(
                        _scheduleLabel(),
                        style: const TextStyle(
                          fontSize: 12,
                          color: ClaudianColors.textSecondary,
                        ),
                      ),
                    if (item.externalSourceId != null)
                      _SourceChip(label: '外部日历', background: ClaudianColors.primaryUltraLight, textColor: ClaudianColors.primary),
                    if (item.externalRemovedAt != null)
                      const _SourceChip(label: '外部已移除', background: Color(0xFFF3F4F6), textColor: ClaudianColors.textSecondary),
                  ],
                ),
              ],
            ),
          ),
          // 右侧操作
          if (canComplete)
            _CompleteButton(onTap: () => onComplete(item.id))
          else if (item.isReadOnly && !isCompleted)
            const _SourceChip(label: '只读', background: Color(0xFFFCE7F3), textColor: Color(0xFFDB2777))
          else if (isCompleted)
            Container(
              width: 22,
              height: 22,
              alignment: Alignment.center,
              decoration: const BoxDecoration(
                shape: BoxShape.circle,
                color: ClaudianColors.primary,
              ),
              child: const Icon(Icons.check, size: 14, color: Colors.white),
            ),
        ],
      ),
    );
  }

  Color _iconBgColor() {
    if (item.status == ItemStatus.completed) return ClaudianColors.green;
    switch (item.type) {
      case ItemType.calendar:
        return ClaudianColors.yellow;
      case ItemType.todo:
        return ClaudianColors.primaryUltraLight;
      case ItemType.memo:
        return ClaudianColors.green;
    }
  }

  String _emoji() {
    if (item.status == ItemStatus.completed) return '✓';
    return ClaudianEmojis.itemTypeEmoji[item.type] ?? '📝';
  }

  String _scheduleLabel() {
    final scheduled = item.scheduledAt!;
    final now = DateTime.now();
    final isToday = scheduled.year == now.year &&
        scheduled.month == now.month &&
        scheduled.day == now.day;
    final time = '${scheduled.hour.toString().padLeft(2, '0')}:${scheduled.minute.toString().padLeft(2, '0')}';
    if (isToday) return '⏰ 今天 $time · ${_typeLabel()}';
    return '⏰ ${scheduled.month}/${scheduled.day} $time · ${_typeLabel()}';
  }

  String _typeLabel() {
    switch (item.type) {
      case ItemType.calendar:
        return '日程';
      case ItemType.todo:
        return '待办';
      case ItemType.memo:
        return '备忘';
    }
  }
}

class _SourceChip extends StatelessWidget {
  const _SourceChip({
    required this.label,
    required this.background,
    required this.textColor,
  });

  final String label;
  final Color background;
  final Color textColor;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: textColor),
      ),
    );
  }
}

/// 完成圆圈按钮，带按下缩放反馈
class _CompleteButton extends StatefulWidget {
  const _CompleteButton({required this.onTap});
  final VoidCallback onTap;

  @override
  State<_CompleteButton> createState() => _CompleteButtonState();
}

class _CompleteButtonState extends State<_CompleteButton> {
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTapDown: (_) => setState(() => _pressed = true),
      onTapCancel: () => setState(() => _pressed = false),
      onTapUp: (_) {
        setState(() => _pressed = false);
        widget.onTap();
      },
      child: AnimatedScale(
        scale: _pressed ? 0.8 : 1.0,
        duration: const Duration(milliseconds: 120),
        curve: Curves.easeOut,
        child: Container(
          width: 22,
          height: 22,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            border: Border.all(color: ClaudianColors.primaryLight, width: 2),
          ),
        ),
      ),
    );
  }
}
