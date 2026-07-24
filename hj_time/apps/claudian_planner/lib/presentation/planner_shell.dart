import 'package:flutter/material.dart';

import '../application/planner_controller_base.dart';
import 'board_page.dart';
import 'chat_page.dart';
import 'farm_page.dart';
import 'theme.dart';

class PlannerShell extends StatefulWidget {
  const PlannerShell({super.key, required this.controller});
  final PlannerControllerBase controller;

  @override
  State<PlannerShell> createState() => _PlannerShellState();
}

class _PlannerShellState extends State<PlannerShell> {
  var index = 0;
  late final List<Widget> _pages;

  static const _destinations = <_NavDestination>[
    _NavDestination(emoji: '📋', label: '看板'),
    _NavDestination(emoji: '💬', label: '对话'),
    _NavDestination(emoji: '🌻', label: '农场'),
  ];

  @override
  void initState() {
    super.initState();
    // IndexedStack 缓存三页，避免未显示页持续重建
    _pages = [
      BoardPage(controller: widget.controller),
      ChatPage(controller: widget.controller),
      FarmPage(controller: widget.controller),
    ];
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: ClaudianColors.background,
      body: IndexedStack(index: index, children: _pages),
      bottomNavigationBar: _CapsuleNav(
        destinations: _destinations,
        index: index,
        onTap: (next) => setState(() => index = next),
      ),
    );
  }
}

class _NavDestination {
  const _NavDestination({required this.emoji, required this.label});
  final String emoji;
  final String label;
}

class _CapsuleNav extends StatelessWidget {
  const _CapsuleNav({
    required this.destinations,
    required this.index,
    required this.onTap,
  });

  final List<_NavDestination> destinations;
  final int index;
  final ValueChanged<int> onTap;

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 8),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(ClaudianRadii.chip),
            border: Border.all(color: ClaudianColors.primaryUltraLight),
            boxShadow: ClaudianShadows.nav,
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: [
              for (var i = 0; i < destinations.length; i++)
                _NavButton(
                  destination: destinations[i],
                  selected: i == index,
                  onTap: () => onTap(i),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _NavButton extends StatelessWidget {
  const _NavButton({
    required this.destination,
    required this.selected,
    required this.onTap,
  });

  final _NavDestination destination;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final emoji = destination.emoji;
    final label = destination.label;
    final labelColor = selected ? ClaudianColors.primary : ClaudianColors.textSecondary;

    return GestureDetector(
      onTap: onTap,
      behavior: HitTestBehavior.opaque,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 240),
        curve: Curves.easeInOut,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
        decoration: BoxDecoration(
          color: selected ? ClaudianColors.primaryUltraLight : Colors.transparent,
          borderRadius: BorderRadius.circular(999),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 36,
              height: 36,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                gradient: selected ? ClaudianGradients.primaryButton : null,
                color: selected ? null : ClaudianColors.primaryUltraLight,
              ),
              child: Text(emoji, style: TextStyle(fontSize: 18, color: selected ? Colors.white : null)),
            ),
            const SizedBox(width: 8),
            AnimatedSize(
              duration: const Duration(milliseconds: 200),
              curve: Curves.easeInOut,
              child: Text(
                selected ? label : '',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  color: labelColor,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
