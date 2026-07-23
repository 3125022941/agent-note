import 'package:flutter/material.dart';

import '../application/planner_controller.dart';
import 'board_page.dart';
import 'chat_page.dart';
import 'farm_page.dart';

class PlannerShell extends StatefulWidget {
  const PlannerShell({super.key, required this.controller});
  final PlannerController controller;

  @override
  State<PlannerShell> createState() => _PlannerShellState();
}

class _PlannerShellState extends State<PlannerShell> {
  var index = 0;

  @override
  Widget build(BuildContext context) {
    final pages = [
      BoardPage(controller: widget.controller),
      ChatPage(controller: widget.controller),
      FarmPage(controller: widget.controller),
    ];
    return Scaffold(
      body: pages[index],
      bottomNavigationBar: NavigationBar(
        selectedIndex: index,
        onDestinationSelected: (next) => setState(() => index = next),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.view_kanban), label: '看板'),
          NavigationDestination(icon: Icon(Icons.chat), label: '对话'),
          NavigationDestination(icon: Icon(Icons.yard), label: '农场'),
        ],
      ),
    );
  }
}
