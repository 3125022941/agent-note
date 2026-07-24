import 'dart:ui';

import 'package:flutter/material.dart';

import '../application/planner_controller_base.dart';
import '../domain/item.dart';
import 'theme.dart';

class FarmPage extends StatefulWidget {
  const FarmPage({super.key, required this.controller});
  final PlannerControllerBase controller;

  @override
  State<FarmPage> createState() => _FarmPageState();
}

class _FarmPageState extends State<FarmPage> {
  int? _previousStage;

  @override
  void initState() {
    super.initState();
    widget.controller.addListener(_onFarmChanged);
  }

  @override
  void dispose() {
    widget.controller.removeListener(_onFarmChanged);
    super.dispose();
  }

  void _onFarmChanged() {
    if (!mounted) return;
    final stage = widget.controller.snapshot.farm.growthStage;
    if (_previousStage != null && stage > _previousStage!) {
      final stageName = ClaudianEmojis.farmStageName[stage > 4 ? 4 : stage] ?? '向日葵';
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('🎉 $stageName 升级啦！'),
          duration: const Duration(seconds: 2),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
    _previousStage = stage;
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: widget.controller,
    builder: (context, _) {
      final snapshot = widget.controller.snapshot;
      final farm = snapshot.farm;
      final isEmpty = !farm.isVisible || (farm.growthStage == 0 && farm.nutrients == 0);

      // 初始化 _previousStage（首次 build）
      _previousStage ??= farm.growthStage;

      // 派生三属性（不改 FarmState 模型）
      final sunlight = snapshot.items
          .where((i) => i.type == ItemType.calendar && i.status == ItemStatus.completed)
          .length;
      final water = snapshot.items
          .where((i) => i.type == ItemType.todo && i.status == ItemStatus.completed)
          .length;
      final weeklyCompleted = snapshot.items
          .where((i) => i.status == ItemStatus.completed)
          .length;

      return Scaffold(
        backgroundColor: ClaudianColors.background,
        body: Container(
          decoration: const BoxDecoration(gradient: ClaudianGradients.farmBackground),
          child: SafeArea(
            child: isEmpty
                ? _EmptyFarm(visible: farm.isVisible)
                : _FarmContent(
                    growthStage: farm.growthStage,
                    nutrients: farm.nutrients,
                    sunlight: sunlight,
                    water: water,
                    weeklyCompleted: weeklyCompleted,
                  ),
          ),
        ),
      );
    },
  );
}

class _EmptyFarm extends StatelessWidget {
  const _EmptyFarm({required this.visible});
  final bool visible;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            visible ? '🌰' : '🌱',
            style: const TextStyle(fontSize: 60),
          ),
          const SizedBox(height: 12),
          Text(
            visible ? '完成任务开始种地吧～' : '农场已隐藏',
            style: const TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: ClaudianColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }
}

class _FarmContent extends StatelessWidget {
  const _FarmContent({
    required this.growthStage,
    required this.nutrients,
    required this.sunlight,
    required this.water,
    required this.weeklyCompleted,
  });

  final int growthStage;
  final int nutrients;
  final int sunlight;
  final int water;
  final int weeklyCompleted;

  @override
  Widget build(BuildContext context) {
    final stage = growthStage > 4 ? 4 : growthStage;
    final emoji = ClaudianEmojis.farmStageEmoji[stage] ?? '🌻';
    final stageName = ClaudianEmojis.farmStageName[stage] ?? '向日葵';
    final remaining = 3 - nutrients;
    final upgradeHint = remaining > 0
        ? '再完成 $remaining 项就可以升级啦！'
        : '已经是最高阶段啦～';

    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 80),
      children: [
        // Header
        const Center(
          child: Text(
            '🌻 我的小农场',
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w800,
              color: Color(0xFF166534),
            ),
          ),
        ),
        const SizedBox(height: 4),
        const Center(
          child: Text(
            '完成任务，陪作物一起长大～',
            style: TextStyle(fontSize: 12, color: Color(0xFF15803D)),
          ),
        ),
        const SizedBox(height: 24),
        // 作物大图
        Center(
          child: Column(
            children: [
              Text(emoji, style: const TextStyle(fontSize: 80)),
              const SizedBox(height: 8),
              Text(
                stageName,
                style: const TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w700,
                  color: Color(0xFF166534),
                ),
              ),
              const SizedBox(height: 4),
              Text(
                upgradeHint,
                style: const TextStyle(fontSize: 12, color: Color(0xFF15803D)),
              ),
            ],
          ),
        ),
        const SizedBox(height: 24),
        // 三属性
        Row(
          children: [
            Expanded(
              child: _AttributeCard(
                emoji: '☀️',
                label: '阳光',
                value: sunlight,
                color: const Color(0xFFD97706),
                valueKey: const ValueKey('sunlight-value'),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: _AttributeCard(
                emoji: '💧',
                label: '水分',
                value: water,
                color: const Color(0xFF0284C7),
                valueKey: const ValueKey('water-value'),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: _AttributeCard(
                emoji: '🌟',
                label: '养分',
                value: nutrients,
                color: const Color(0xFFCA8A04),
                valueKey: const ValueKey('nutrients-value'),
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),
        // 成长进度
        _GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    '🌿 成长进度',
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                      color: Color(0xFF166534),
                    ),
                  ),
                  Text(
                    '$nutrients / 3',
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                      color: Color(0xFF166534),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              ClipRRect(
                borderRadius: BorderRadius.circular(999),
                child: SizedBox(
                  height: 8,
                  child: Stack(
                    children: [
                      Container(color: ClaudianColors.green),
                      AnimatedContainer(
                        duration: const Duration(milliseconds: 300),
                        curve: Curves.easeOut,
                        width: double.infinity,
                        // 用 FractionallyAlignedBox 控制宽度比例
                        child: FractionallySizedBox(
                          alignment: Alignment.centerLeft,
                          widthFactor: (nutrients / 3).clamp(0.0, 1.0),
                          child: Container(
                            decoration: BoxDecoration(
                              borderRadius: BorderRadius.circular(999),
                              gradient: const LinearGradient(
                                colors: [Color(0xFF22C55E), Color(0xFF4ADE80)],
                              ),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        // 本周成就
        _GlassCard(
          child: Center(
            child: Column(
              children: [
                Text(
                  '🎉 本周完成了 $weeklyCompleted 项任务',
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                    color: Color(0xFF166534),
                  ),
                ),
                const SizedBox(height: 4),
                const Text(
                  '小嫩芽马上就要开花啦～继续加油！',
                  style: TextStyle(fontSize: 11, color: Color(0xFF15803D)),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _AttributeCard extends StatelessWidget {
  const _AttributeCard({
    required this.emoji,
    required this.label,
    required this.value,
    required this.color,
    this.valueKey,
  });

  final String emoji;
  final String label;
  final int value;
  final Color color;
  final Key? valueKey;

  @override
  Widget build(BuildContext context) {
    return _GlassCard(
      child: Column(
        children: [
          Text(emoji, style: const TextStyle(fontSize: 24)),
          const SizedBox(height: 4),
          Text(
            label,
            style: const TextStyle(fontSize: 11, color: ClaudianColors.textSecondary),
          ),
          const SizedBox(height: 2),
          Text(
            '$value',
            key: valueKey,
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w800,
              color: color,
            ),
          ),
        ],
      ),
    );
  }
}

class _GlassCard extends StatelessWidget {
  const _GlassCard({required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(14),
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 10, sigmaY: 10),
        child: Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: const Color(0xB3FFFFFF), // white @ 70%
            borderRadius: BorderRadius.circular(14),
          ),
          child: child,
        ),
      ),
    );
  }
}
