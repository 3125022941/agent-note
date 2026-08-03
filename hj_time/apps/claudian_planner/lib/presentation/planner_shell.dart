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

class _PlannerShellState extends State<PlannerShell>
    with WidgetsBindingObserver {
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
    WidgetsBinding.instance.addObserver(this);
    // IndexedStack 缓存三页，避免未显示页持续重建
    _pages = [
      BoardPage(controller: widget.controller),
      ChatPage(controller: widget.controller),
      FarmPage(controller: widget.controller),
    ];
    // 启动主动消息轮询（立即拉一次）
    widget.controller.startProactivePolling();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    widget.controller.pauseProactivePolling();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    switch (state) {
      case AppLifecycleState.paused:
      case AppLifecycleState.inactive:
        widget.controller.pauseProactivePolling();
      case AppLifecycleState.resumed:
        widget.controller.resumeProactivePolling();
      case AppLifecycleState.detached:
      case AppLifecycleState.hidden:
        break;
    }
  }

  void _onTap(int next) {
    setState(() => index = next);
    // 切到对话 tab 时清未读红点（chat_page initState 也会清，这里双保险）
    if (next == 1) {
      widget.controller.markProactiveRead();
    }
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) => Scaffold(
        backgroundColor: ClaudianColors.background,
        body: IndexedStack(index: index, children: _pages),
        bottomNavigationBar: _CapsuleNav(
          destinations: _destinations,
          index: index,
          onTap: _onTap,
          unreadChat: widget.controller.unreadProactiveCount,
        ),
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
    this.unreadChat = 0,
  });

  final List<_NavDestination> destinations;
  final int index;
  final ValueChanged<int> onTap;
  final int unreadChat;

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
                  badge: i == 1 && unreadChat > 0 ? unreadChat : 0,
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
    this.badge = 0,
  });

  final _NavDestination destination;
  final bool selected;
  final VoidCallback onTap;

  /// >0 时在 emoji 右上角显示红色数字徽标。
  final int badge;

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
            Stack(
              clipBehavior: Clip.none,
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
                if (badge > 0)
                  Positioned(
                    right: -2,
                    top: -2,
                    child: Container(
                      constraints: const BoxConstraints(minWidth: 16),
                      height: 16,
                      padding: const EdgeInsets.symmetric(horizontal: 3),
                      alignment: Alignment.center,
                      decoration: BoxDecoration(
                        color: const Color(0xFFEF4444),
                        border: Border.all(color: Colors.white, width: 1.5),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        badge > 9 ? '9+' : '$badge',
                        style: const TextStyle(
                          fontSize: 9,
                          fontWeight: FontWeight.w800,
                          color: Colors.white,
                        ),
                      ),
                    ),
                  ),
              ],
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
