import 'package:flutter/material.dart';

import '../application/draft_parser.dart';
import '../application/planner_controller.dart';

class ChatPage extends StatefulWidget {
  const ChatPage({super.key, required this.controller});
  final PlannerController controller;

  @override
  State<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends State<ChatPage> {
  final _message = TextEditingController();

  @override
  void dispose() {
    _message.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: widget.controller,
    builder: (context, _) {
      final draft = widget.controller.pendingDraft;
      return Scaffold(
        appBar: AppBar(title: const Text('对话计划')),
        body: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            children: [
              Expanded(
                child: draft is DraftReady
                    ? _ConfirmationCard(
                        draft: draft,
                        isConfirming: widget.controller.isConfirmingDraft,
                        onConfirm: widget.controller.confirmDraft,
                        onCancel: widget.controller.cancelDraft,
                      )
                    : draft is NeedsClarification
                    ? Align(
                        alignment: Alignment.topLeft,
                        child: Text(draft.question),
                      )
                    : const Align(
                        alignment: Alignment.topLeft,
                        child: Text('告诉我你的日程、待办或备忘。'),
                      ),
              ),
              if (widget.controller.lastImportMessage != null)
                Align(
                  alignment: Alignment.centerLeft,
                  child: Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: Text(widget.controller.lastImportMessage!),
                  ),
                ),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: widget.controller.importCalendar,
                  icon: const Icon(Icons.calendar_month),
                  label: const Text('导入日历'),
                ),
              ),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _message,
                      decoration: const InputDecoration(
                        hintText: '例如：明晚 8 点健身',
                      ),
                      onSubmitted: (_) => _send(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilledButton(onPressed: _send, child: const Text('发送')),
                ],
              ),
            ],
          ),
        ),
      );
    },
  );

  Future<void> _send() async {
    await widget.controller.submitMessage(_message.text);
    _message.clear();
  }
}

class _ConfirmationCard extends StatelessWidget {
  const _ConfirmationCard({
    required this.draft,
    required this.isConfirming,
    required this.onConfirm,
    required this.onCancel,
  });
  final DraftReady draft;
  final bool isConfirming;
  final Future<void> Function() onConfirm;
  final VoidCallback onCancel;

  @override
  Widget build(BuildContext context) {
    final item = draft.item;
    final time = item.scheduledAt;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('请确认', style: TextStyle(fontWeight: FontWeight.bold)),
            Text(item.title),
            if (time != null) Text('${time.toLocal()} · ${item.timeZone}'),
            const SizedBox(height: 12),
            Row(
              children: [
                FilledButton(
                  onPressed: isConfirming ? null : onConfirm,
                  child: Text(isConfirming ? '保存中...' : '确认'),
                ),
                const SizedBox(width: 8),
                TextButton(onPressed: onCancel, child: const Text('取消')),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
