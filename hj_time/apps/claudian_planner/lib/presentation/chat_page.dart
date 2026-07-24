import 'package:flutter/material.dart';

import '../api/dtos.dart' as api;
import '../application/api_planner_controller.dart';
import '../application/conversation_message.dart';
import '../application/draft_parser.dart';
import '../application/planner_controller_base.dart';
import 'theme.dart';

class ChatPage extends StatefulWidget {
  const ChatPage({super.key, required this.controller});
  final PlannerControllerBase controller;

  @override
  State<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends State<ChatPage> {
  final _message = TextEditingController();
  final _scroll = ScrollController();
  final _focus = FocusNode();

  @override
  void initState() {
    super.initState();
    // 滚动逻辑改成监听 controller，不再在 build 里注册 postFrameCallback
    widget.controller.addListener(_onControllerChanged);
  }

  void _onControllerChanged() {
    if (!mounted) return;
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

  @override
  void dispose() {
    widget.controller.removeListener(_onControllerChanged);
    _message.dispose();
    _scroll.dispose();
    _focus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: widget.controller,
    builder: (context, _) {
      final controller = widget.controller;
      final liveEvents = _liveAgentEvents(controller);
      final hasMessages = controller.messages.isNotEmpty || liveEvents != null;
      return Scaffold(
        backgroundColor: ClaudianColors.background,
        appBar: AppBar(
          title: const Text('对话计划'),
          backgroundColor: Colors.transparent,
          elevation: 0,
        ),
        body: Padding(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
          child: Column(
            children: [
              Expanded(
                child: !hasMessages
                    ? const _EmptyConversation()
                    : ListView.builder(
                        controller: _scroll,
                        padding: const EdgeInsets.symmetric(vertical: 8),
                        itemCount: controller.messages.length +
                            (liveEvents != null ? 1 : 0),
                        itemBuilder: (context, index) {
                          if (index == controller.messages.length &&
                              liveEvents != null) {
                            return _AgentEventBubble(events: liveEvents);
                          }
                          final message = controller.messages[index];
                          final showAvatar = _shouldShowAvatar(controller.messages, index);
                          return TweenAnimationBuilder<double>(
                            tween: Tween(begin: 0, end: 1),
                            duration: const Duration(milliseconds: 240),
                            curve: Curves.easeOut,
                            builder: (context, value, child) {
                              return Opacity(
                                opacity: value.clamp(0.0, 1.0),
                                child: Transform.translate(
                                  offset: Offset(0, 8 * (1 - value)),
                                  child: child,
                                ),
                              );
                            },
                            child: _MessageBubble(
                              message: message,
                              isConfirming: controller.isConfirmingDraft,
                              onConfirm: controller.confirmDraft,
                              onCancel: controller.cancelDraft,
                              showAvatar: showAvatar,
                            ),
                          );
                        },
                      ),
              ),
              if (controller.lastImportMessage != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 6, top: 4),
                  child: Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      controller.lastImportMessage!,
                      style: const TextStyle(
                        fontSize: 11,
                        color: ClaudianColors.textSecondary,
                      ),
                    ),
                  ),
                ),
              _QuickActions(
                onImportCalendar: controller.importCalendar,
                onUndo: controller.undoLast,
                onNewTodo: () => _focus.requestFocus(),
              ),
              const SizedBox(height: 8),
              _InputBar(
                controller: _message,
                focus: _focus,
                isSending: controller.isSendingMessage,
                onSend: _send,
              ),
            ],
          ),
        ),
      );
    },
  );

  /// API 模式下流式执行中时，返回实时 Agent 事件；否则返回 null。
  List<api.AgentEvent>? _liveAgentEvents(PlannerControllerBase controller) {
    if (controller is ApiPlannerController &&
        controller.isSendingMessage &&
        controller.agentEvents.isNotEmpty) {
      return controller.agentEvents;
    }
    return null;
  }

  bool _shouldShowAvatar(List<ConversationMessage> messages, int index) {
    if (index == messages.length - 1) return true;
    final current = messages[index];
    final next = messages[index + 1];
    // 仅在连续 assistant 消息的最后一条显示头像
    return !(current.isAssistant && next.isAssistant);
  }

  Future<void> _send() async {
    final text = _message.text.trim();
    if (text.isEmpty) return;
    _message.clear();
    await widget.controller.submitMessage(text);
  }
}

// ---------- 空状态 ----------

class _EmptyConversation extends StatelessWidget {
  const _EmptyConversation();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text('🌱', style: TextStyle(fontSize: 40)),
          SizedBox(height: 8),
          Text(
            '嗨，我是你的小助手',
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w700,
              color: ClaudianColors.primary,
            ),
          ),
          SizedBox(height: 4),
          Text(
            '试试"明晚 8 点健身"',
            style: TextStyle(fontSize: 11, color: ClaudianColors.textSecondary),
          ),
        ],
      ),
    );
  }
}

// ---------- 快捷操作 ----------

class _QuickActions extends StatelessWidget {
  const _QuickActions({
    required this.onImportCalendar,
    required this.onUndo,
    required this.onNewTodo,
  });

  final VoidCallback onImportCalendar;
  final VoidCallback onUndo;
  final VoidCallback onNewTodo;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 36,
      child: ListView(
        scrollDirection: Axis.horizontal,
        children: [
          _QuickChip(emoji: '➕', label: '新建待办', onTap: onNewTodo),
          const SizedBox(width: 8),
          _QuickChip(emoji: '📅', label: '导入日历', onTap: onImportCalendar),
          const SizedBox(width: 8),
          _QuickChip(emoji: '↩️', label: '撤销', onTap: onUndo),
        ],
      ),
    );
  }
}

class _QuickChip extends StatelessWidget {
  const _QuickChip({required this.emoji, required this.label, required this.onTap});

  final String emoji;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(999),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(999),
            border: Border.all(color: ClaudianColors.primaryLight),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(emoji, style: const TextStyle(fontSize: 12)),
              const SizedBox(width: 4),
              Text(
                label,
                style: const TextStyle(
                  fontSize: 11,
                  fontWeight: FontWeight.w600,
                  color: ClaudianColors.primary,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// ---------- 输入栏 ----------

class _InputBar extends StatelessWidget {
  const _InputBar({
    required this.controller,
    required this.focus,
    required this.isSending,
    required this.onSend,
  });

  final TextEditingController controller;
  final FocusNode focus;
  final bool isSending;
  final Future<void> Function() onSend;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(4, 4, 4, 4),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: ClaudianColors.primaryUltraLight),
        boxShadow: ClaudianShadows.card,
      ),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: controller,
              focusNode: focus,
              decoration: const InputDecoration(
                hintText: '例如：明晚 8 点健身',
                hintStyle: TextStyle(color: ClaudianColors.textSecondary, fontSize: 13),
                border: InputBorder.none,
                enabledBorder: InputBorder.none,
                focusedBorder: InputBorder.none,
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              ),
              onSubmitted: (_) => onSend(),
            ),
          ),
          // 发送按钮保留 FilledButton + Text('发送') 以兼容测试
          FilledButton(
            onPressed: isSending ? null : onSend,
            style: FilledButton.styleFrom(
              backgroundColor: ClaudianColors.primary,
              foregroundColor: Colors.white,
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(999),
              ),
            ),
            child: Text(isSending ? '理解中...' : '发送'),
          ),
        ],
      ),
    );
  }
}

// ---------- 气泡 ----------

class _MessageBubble extends StatelessWidget {
  const _MessageBubble({
    required this.message,
    required this.isConfirming,
    required this.onConfirm,
    required this.onCancel,
    required this.showAvatar,
  });

  final ConversationMessage message;
  final bool isConfirming;
  final Future<void> Function() onConfirm;
  final VoidCallback onCancel;
  final bool showAvatar;

  @override
  Widget build(BuildContext context) {
    final isUser = message.isUser;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Align(
        alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.end,
          textDirection: isUser ? TextDirection.rtl : TextDirection.ltr,
          children: [
            if (!isUser)
              Padding(
                padding: const EdgeInsets.only(right: 8),
                child: Opacity(
                  opacity: showAvatar ? 1 : 0,
                  child: Container(
                    width: 32,
                    height: 32,
                    alignment: Alignment.center,
                    decoration: const BoxDecoration(
                      shape: BoxShape.circle,
                      gradient: ClaudianGradients.primaryButton,
                    ),
                    child: const Text('🌱', style: TextStyle(fontSize: 16)),
                  ),
                ),
              ),
            ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 280),
              child: _bubbleContent(isUser),
            ),
          ],
        ),
      ),
    );
  }

  Widget _bubbleContent(bool isUser) {
    if (isUser) {
      return Container(
        padding: const EdgeInsets.all(12),
        decoration: const BoxDecoration(
          gradient: ClaudianGradients.primaryButton,
          borderRadius: BorderRadius.only(
            topLeft: Radius.circular(16),
            topRight: Radius.circular(16),
            bottomLeft: Radius.circular(16),
            bottomRight: Radius.circular(0),
          ),
        ),
        child: Text(
          message.text,
          style: const TextStyle(color: Colors.white, fontSize: 14, height: 1.4),
        ),
      );
    }
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: const BorderRadius.only(
          topLeft: Radius.circular(0),
          topRight: Radius.circular(16),
          bottomLeft: Radius.circular(16),
          bottomRight: Radius.circular(16),
        ),
        boxShadow: ClaudianShadows.card,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            message.text,
            style: const TextStyle(
              color: ClaudianColors.textPrimary,
              fontSize: 14,
              height: 1.4,
            ),
          ),
          if (message.draft != null)
            Padding(
              padding: const EdgeInsets.only(top: 10),
              child: _ConfirmationCard(
                draft: message.draft!,
                isConfirming: isConfirming,
                onConfirm: onConfirm,
                onCancel: onCancel,
              ),
            ),
        ],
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
    final timeLabel = time == null
        ? null
        : '${time.month}/${time.day} ${time.hour.toString().padLeft(2, '0')}:${time.minute.toString().padLeft(2, '0')}';
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: ClaudianColors.primaryUltraLight,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: const [
              Text('✨', style: TextStyle(fontSize: 14)),
              SizedBox(width: 4),
              Text(
                '请确认',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  color: ClaudianColors.primary,
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              const Text('📝', style: TextStyle(fontSize: 18)),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item.title,
                      style: const TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w700,
                        color: ClaudianColors.textPrimary,
                      ),
                    ),
                    if (timeLabel != null)
                      Text(
                        '⏰ $timeLabel',
                        style: const TextStyle(
                          fontSize: 11,
                          color: ClaudianColors.textSecondary,
                        ),
                      ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: TextButton(
                  onPressed: isConfirming ? null : onCancel,
                  style: TextButton.styleFrom(
                    foregroundColor: ClaudianColors.textSecondary,
                    backgroundColor: const Color(0xFFF3F4F6),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                    padding: const EdgeInsets.symmetric(vertical: 8),
                  ),
                  child: const Text('取消', style: TextStyle(fontSize: 13)),
                ),
              ),
              const SizedBox(width: 8),
              // 保留 FilledButton + Text('确认'/'保存中...') 以兼容测试
              Expanded(
                child: FilledButton(
                  onPressed: isConfirming ? null : onConfirm,
                  style: FilledButton.styleFrom(
                    backgroundColor: ClaudianColors.primary,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                    padding: const EdgeInsets.symmetric(vertical: 8),
                  ),
                  child: Text(isConfirming ? '保存中...' : '确认'),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

// ---------- Agent 事件流气泡 ----------

class _AgentEventBubble extends StatelessWidget {
  const _AgentEventBubble({required this.events});

  final List<api.AgentEvent> events;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Align(
        alignment: Alignment.centerLeft,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: Container(
                width: 32,
                height: 32,
                alignment: Alignment.center,
                decoration: const BoxDecoration(
                  shape: BoxShape.circle,
                  gradient: ClaudianGradients.primaryButton,
                ),
                child: const Text('🌱', style: TextStyle(fontSize: 16)),
              ),
            ),
            ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 280),
              child: Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: const BorderRadius.only(
                    topLeft: Radius.circular(0),
                    topRight: Radius.circular(16),
                    bottomLeft: Radius.circular(16),
                    bottomRight: Radius.circular(16),
                  ),
                  boxShadow: ClaudianShadows.card,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Row(
                      children: const [
                        _PulsingDot(),
                        SizedBox(width: 6),
                        Text(
                          '小助手正在思考',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w700,
                            color: ClaudianColors.primary,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    for (final event in events) _AgentEventLine(event: event),
                    const SizedBox(height: 4),
                    const _TypingDots(),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _AgentEventLine extends StatelessWidget {
  const _AgentEventLine({required this.event});
  final api.AgentEvent event;

  @override
  Widget build(BuildContext context) {
    return switch (event) {
      api.ThinkingEvent() => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('💭', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  event.text.isEmpty ? '...' : event.text,
                  style: const TextStyle(
                    fontSize: 12,
                    color: ClaudianColors.textSecondary,
                    fontStyle: FontStyle.italic,
                    height: 1.3,
                  ),
                ),
              ),
            ],
          ),
        ),
      api.ToolCallEvent() => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('🔧', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  _formatToolCall(event),
                  style: const TextStyle(
                    fontSize: 12,
                    color: ClaudianColors.textPrimary,
                    height: 1.3,
                  ),
                ),
              ),
            ],
          ),
        ),
      api.ToolResultEvent() => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('✅', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  _formatToolResult(event),
                  style: const TextStyle(
                    fontSize: 12,
                    color: ClaudianColors.textSecondary,
                    height: 1.3,
                  ),
                ),
              ),
            ],
          ),
        ),
      api.MessageEvent() => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Text(
            event.text,
            style: const TextStyle(
              fontSize: 13,
              color: ClaudianColors.textPrimary,
              height: 1.4,
            ),
          ),
        ),
      api.DoneEvent() => const SizedBox.shrink(),
      api.ErrorEvent() => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('⚠️', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  event.message,
                  style: const TextStyle(
                    fontSize: 12,
                    color: Color(0xFFDC2626),
                    height: 1.3,
                  ),
                ),
              ),
            ],
          ),
        ),
    };
  }

  String _formatToolCall(api.ToolCallEvent ev) {
    final args = ev.args;
    final title = args['title'] as String?;
    if (title != null && title.isNotEmpty) {
      return '${ev.tool}($title)';
    }
    return ev.tool;
  }

  String _formatToolResult(api.ToolResultEvent ev) {
    final result = ev.result;
    final ok = result['ok'] as bool? ?? result['success'] as bool?;
    if (ok == true) return '${ev.tool} ✓';
    if (ok == false) return '${ev.tool} ✗';
    return ev.tool;
  }
}

class _PulsingDot extends StatefulWidget {
  const _PulsingDot();
  @override
  State<_PulsingDot> createState() => _PulsingDotState();
}

class _PulsingDotState extends State<_PulsingDot>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;

  @override
  void initState() {
    super.initState();
    _c = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    )..repeat(reverse: true);
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) =>
      AnimatedBuilder(
        animation: _c,
        builder: (context, _) {
          final opacity = 0.3 + 0.7 * _c.value;
          return Opacity(
            opacity: opacity,
            child: Container(
              width: 8,
              height: 8,
              decoration: const BoxDecoration(
                color: ClaudianColors.primary,
                shape: BoxShape.circle,
              ),
            ),
          );
        },
      );
}

class _TypingDots extends StatefulWidget {
  const _TypingDots();
  @override
  State<_TypingDots> createState() => _TypingDotsState();
}

class _TypingDotsState extends State<_TypingDots>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;

  @override
  void initState() {
    super.initState();
    _c = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1100),
    )..repeat();
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _c,
      builder: (context, _) {
        return Row(
          mainAxisSize: MainAxisSize.min,
          children: List.generate(3, (i) {
            final t = (_c.value * 3 - i * 0.6) % 1.0;
            final scale = (t < 0.4 ? t / 0.4 : (1 - t) / 0.6).clamp(0.4, 1.0);
            return Padding(
              padding: const EdgeInsets.only(right: 3),
              child: Transform.scale(
                scale: scale,
                child: Container(
                  width: 5,
                  height: 5,
                  decoration: const BoxDecoration(
                    color: ClaudianColors.primaryLight,
                    shape: BoxShape.circle,
                  ),
                ),
              ),
            );
          }),
        );
      },
    );
  }
}
