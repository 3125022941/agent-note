import 'package:flutter/material.dart';

import '../application/planner_controller.dart';
import '../domain/item.dart';

class BoardPage extends StatelessWidget {
  const BoardPage({super.key, required this.controller});
  final PlannerController controller;

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: controller,
    builder: (context, _) {
      final items = controller.snapshot.items;
      return Scaffold(
        appBar: AppBar(title: const Text('计划看板')),
        body: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _section(
              'Today',
              items
                  .where(
                    (item) =>
                        item.status == ItemStatus.open &&
                        item.scheduledAt != null,
                  )
                  .toList(),
            ),
            _section('Upcoming', const []),
            _section(
              'Inbox',
              items
                  .where(
                    (item) =>
                        item.status == ItemStatus.open &&
                        item.scheduledAt == null,
                  )
                  .toList(),
            ),
            _section(
              'Completed',
              items
                  .where((item) => item.status == ItemStatus.completed)
                  .toList(),
            ),
          ],
        ),
      );
    },
  );

  Widget _section(String title, List<PlannerItem> items) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
      for (final item in items)
        ListTile(
          title: Text(item.title),
          subtitle: Wrap(
            spacing: 6,
            runSpacing: 4,
            children: [
              Text(item.type.name),
              if (item.externalSourceId != null)
                const Chip(label: Text('外部日历')),
              if (item.isReadOnly) const Chip(label: Text('只读')),
              if (item.externalRemovedAt != null)
                const Chip(label: Text('外部已移除')),
            ],
          ),
          trailing: item.status == ItemStatus.open && !item.isReadOnly
              ? TextButton(
                  onPressed: () => controller.complete(item.id),
                  child: const Text('完成'),
                )
              : null,
        ),
      const SizedBox(height: 12),
    ],
  );
}
