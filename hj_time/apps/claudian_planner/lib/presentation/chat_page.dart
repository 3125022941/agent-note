import 'package:flutter/material.dart';

import '../application/conversation_message.dart';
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
  final _scroll = ScrollController();

  @override
  void dispose() {
    _message.dispose();
    _scroll.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: widget.controller,
    builder: (context, _) {
      _scheduleScrollToBottom();
      return Scaffold(
        appBar: AppBar(title: const Text('对话计划')),
        body: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            children: [
              Expanded(
                child: widget.controller.messages.isEmpty
                    ? const Align(
                        alignment: Alignment.topLeft,
                        child: Text('告诉我你的日程、待办或备忘。'),
                      )
                    : ListView.builder(
                        controller: _scroll,
                        itemCount: widget.controller.messages.length,
                        itemBuilder: (context, index) {
                          final message = widget.controller.messages[index];
                          return _MessageBubble(
                            message: message,
                            isConfirming: widget.controller.isConfirmingDraft,
                            onConfirm: widget.controller.confirmDraft,
                            onCancel: widget.controller.cancelDraft,
                          );
                        },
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
                  FilledButton(
                    onPressed: widget.controller.isSendingMessage
                        ? null
                        : _send,
                    child: Text(
                      widget.controller.isSendingMessage ? '理解中...' : '发送',
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      );
    },
  );

  void _scheduleScrollToBottom() {
    if (widget.controller.messages.isEmpty) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_scroll.hasClients) return;
      _scroll.animateTo(
        _scroll.position.maxScrollExtent,
        duration: const Duration(milliseconds: 160),
        curve: Curves.easeOut,
      );
    });
  }

  Future<void> _send() async {
    final text = _message.text.trim();
    if (text.isEmpty) return;
    _message.clear();
    await widget.controller.submitMessage(text);
  }
}

class _MessageBubble extends StatelessWidget {
  const _MessageBubble({
    required this.message,
    required this.isConfirming,
    required this.onConfirm,
    required this.onCancel,
  });

  final ConversationMessage message;
  final bool isConfirming;
  final Future<void> Function() onConfirm;
  final VoidCallback onCancel;

  @override
  Widget build(BuildContext context) {
    final isUser = message.isUser;
    final bubbleColor = isUser
        ? Theme.of(context).colorScheme.primaryContainer
        : Theme.of(context).colorScheme.surfaceContainerHighest;
    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 520),
        child: Card(
          color: bubbleColor,
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: isUser
                  ? CrossAxisAlignment.end
                  : CrossAxisAlignment.start,
              children: [
                Text(message.text),
                if (message.draft != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: _ConfirmationCard(
                      draft: message.draft!,
                      isConfirming: isConfirming,
                      onConfirm: onConfirm,
                      onCancel: onCancel,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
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
