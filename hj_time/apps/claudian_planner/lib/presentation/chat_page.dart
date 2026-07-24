import 'package:flutter/material.dart';

import '../api/dtos.dart' as api;
import '../application/api_planner_controller.dart';
import '../application/conversation_message.dart';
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
          title: const Text('CATO 计划喵'),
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
                onBoard: controller.refresh,
                onToday: () => _fillDraft('老大，帮我整理今天安排'),
                onReminder: () => _fillDraft('提醒我 '),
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

  void _fillDraft(String text) {
    _message.text = text;
    _message.selection = TextSelection.collapsed(offset: text.length);
    _focus.requestFocus();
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
            '老大，今天想安排点什么喵？',
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w700,
              color: ClaudianColors.primary,
            ),
          ),
          SizedBox(height: 4),
          Text(
            '试试“明天上午十点项目会，提醒我”',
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
    required this.onBoard,
    required this.onToday,
    required this.onReminder,
    required this.onUndo,
    required this.onNewTodo,
  });

  final VoidCallback onBoard;
  final VoidCallback onToday;
  final VoidCallback onReminder;
  final VoidCallback onUndo;
  final VoidCallback onNewTodo;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 36,
      child: ListView(
        scrollDirection: Axis.horizontal,
        children: [
          _QuickChip(emoji: '🗂️', label: '看板', onTap: onBoard),
          const SizedBox(width: 8),
          _QuickChip(emoji: '📋', label: '今天安排', onTap: onToday),
          const SizedBox(width: 8),
          _QuickChip(emoji: '⏰', label: '提醒我', onTap: onReminder),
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
                hintText: '和 CATO 说：明天上午十点项目会，提醒我',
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
            child: Text(isSending ? '整理中...' : '发送'),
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
    required this.showAvatar,
  });

  final ConversationMessage message;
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
                  child: const _CatAvatar(size: 34),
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
          color: Color(0xFFDCEBFF),
          borderRadius: BorderRadius.only(
            topLeft: Radius.circular(16),
            topRight: Radius.circular(16),
            bottomLeft: Radius.circular(16),
            bottomRight: Radius.circular(0),
          ),
        ),
        child: Text(
          message.text,
          style: const TextStyle(
            color: Color(0xFF1F3A5F),
            fontSize: 14,
            height: 1.4,
          ),
        ),
      );
    }
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xFFF0F1F4),
        borderRadius: const BorderRadius.only(
          topLeft: Radius.circular(6),
          topRight: Radius.circular(8),
          bottomLeft: Radius.circular(8),
          bottomRight: Radius.circular(8),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            _formatAssistantText(message.text),
            style: const TextStyle(
              color: ClaudianColors.textPrimary,
              fontSize: 14,
              height: 1.4,
            ),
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
              child: const _CatAvatar(size: 34),
            ),
            ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 280),
              child: Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFFF0F1F4),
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
                          'CATO 正在整理',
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
      api.ThinkingEvent(:final text) => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('💭', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  text.isEmpty ? '正在理解老大的安排...' : text,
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
      api.ToolCallEvent(:final tool, :final args) => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('🔧', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  _formatToolCall(tool, args),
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
      api.ToolResultEvent(:final tool, :final result) => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('✅', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  _formatToolResult(tool, result),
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
      api.MessageEvent(:final text) => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Text(
            text,
            style: const TextStyle(
              fontSize: 13,
              color: ClaudianColors.textPrimary,
              height: 1.4,
            ),
          ),
        ),
      api.DoneEvent() => const SizedBox.shrink(),
      api.ErrorEvent(:final message) => Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('⚠️', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  message,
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

  String _formatToolCall(String tool, Map<String, dynamic> args) {
    final title = args['title'] as String?;
    if (title != null && title.isNotEmpty) {
      return '正在记录：$title';
    }
    if (tool == 'query_items') return '正在翻看安排';
    if (tool == 'reschedule_item') return '正在调整时间';
    return '正在处理';
  }

  String _formatToolResult(String tool, Map<String, dynamic> result) {
    final ok = result['ok'] as bool? ?? result['success'] as bool?;
    if (ok == false || result['status'] == 'error') return '没处理成，等老大确认一下';
    if (tool == 'create_item') return '已记录';
    if (tool == 'query_items') return '已整理';
    if (tool == 'reschedule_item') return '已改好';
    return '已完成';
  }
}

String _formatAssistantText(String text) {
  final trimmed = text.trim();
  if (trimmed.isEmpty) return '已完成喵。';
  if (trimmed.contains('喵') || trimmed.contains('老大')) return trimmed;
  return '$trimmed 喵';
}

class _CatAvatar extends StatelessWidget {
  const _CatAvatar({required this.size});
  final double size;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size,
      height: size,
      child: CustomPaint(
        size: Size.square(size),
        painter: _CatAvatarPainter(),
      ),
    );
  }
}

class _CatAvatarPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final badge = Paint()..color = const Color(0xFFFF1493);
    final black = Paint()..color = const Color(0xFF101014);
    final innerEar = Paint()..color = const Color(0xFFFF7AC1);
    final face = Paint()..color = const Color(0xFFFF4FB3);
    final shine = Paint()..color = Colors.white;
    final faceStroke = Paint()
      ..color = const Color(0xFFFF4FB3)
      ..strokeWidth = size.width * 0.045
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;

    final radius = size.shortestSide / 2;
    final center = Offset(radius, radius);
    canvas.drawCircle(center, radius, badge);

    final leftEar = Path()
      ..moveTo(size.width * 0.20, size.height * 0.40)
      ..lineTo(size.width * 0.30, size.height * 0.15)
      ..lineTo(size.width * 0.45, size.height * 0.34)
      ..close();
    final rightEar = Path()
      ..moveTo(size.width * 0.55, size.height * 0.34)
      ..lineTo(size.width * 0.70, size.height * 0.15)
      ..lineTo(size.width * 0.80, size.height * 0.40)
      ..close();
    canvas.drawPath(leftEar, black);
    canvas.drawPath(rightEar, black);

    canvas.drawPath(
      Path()
        ..moveTo(size.width * 0.30, size.height * 0.24)
        ..lineTo(size.width * 0.34, size.height * 0.34)
        ..lineTo(size.width * 0.39, size.height * 0.30)
        ..close(),
      innerEar,
    );
    canvas.drawPath(
      Path()
        ..moveTo(size.width * 0.70, size.height * 0.24)
        ..lineTo(size.width * 0.61, size.height * 0.30)
        ..lineTo(size.width * 0.66, size.height * 0.34)
        ..close(),
      innerEar,
    );

    canvas.drawOval(
      Rect.fromLTWH(
        size.width * 0.17,
        size.height * 0.26,
        size.width * 0.66,
        size.height * 0.63,
      ),
      black,
    );

    canvas.drawCircle(
      Offset(size.width * 0.38, size.height * 0.53),
      size.width * 0.055,
      face,
    );
    canvas.drawCircle(
      Offset(size.width * 0.62, size.height * 0.53),
      size.width * 0.055,
      face,
    );
    canvas.drawCircle(
      Offset(size.width * 0.40, size.height * 0.50),
      size.width * 0.015,
      shine,
    );
    canvas.drawCircle(
      Offset(size.width * 0.64, size.height * 0.50),
      size.width * 0.015,
      shine,
    );
    canvas.drawCircle(
      Offset(size.width * 0.50, size.height * 0.65),
      size.width * 0.035,
      face,
    );
    canvas.drawArc(
      Rect.fromLTWH(
        size.width * 0.40,
        size.height * 0.63,
        size.width * 0.10,
        size.height * 0.10,
      ),
      0.2,
      2.2,
      false,
      faceStroke,
    );
    canvas.drawArc(
      Rect.fromLTWH(
        size.width * 0.50,
        size.height * 0.63,
        size.width * 0.10,
        size.height * 0.10,
      ),
      0.7,
      2.2,
      false,
      faceStroke,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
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
