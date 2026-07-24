/// API 后端版 PlannerController：消费 REST + SSE，与本地 [PlannerController] 并存。
///
/// - 数据源：Python 后端 REST（/items、/farm）。
/// - 对话：POST /chat SSE 流，实时产出 [api.AgentEvent]。
/// - Agent 完全自主：直接通过 tool 写入计划项，因此没有 draft 确认流程，
///   [confirmDraft]/[cancelDraft]/[isConfirmingDraft] 保留为空操作以兼容现有 UI。
library;

import 'dart:async';

import 'package:flutter/foundation.dart';

import '../api/dtos.dart' as api;
import '../api/planner_api_client.dart';
import '../domain/farm.dart';
import '../domain/item.dart';
import '../domain/planner_repository.dart';
import 'conversation_message.dart';
import 'planner_controller_base.dart';

class ApiPlannerController extends PlannerControllerBase {
  ApiPlannerController({
    required this.client,
    required this.now,
    required this.timeZone,
  });

  final PlannerApiClient client;
  final DateTime Function() now;
  final String Function() timeZone;

  PlannerSnapshot _snapshot = PlannerSnapshot.empty();
  PlannerSnapshot get snapshot => _snapshot;

  final List<ConversationMessage> _messages = [];
  List<ConversationMessage> get messages => List.unmodifiable(_messages);

  /// 当前/最近一次 Agent 流式执行的事件序列，供对话页实时渲染。
  final List<api.AgentEvent> _agentEvents = [];
  List<api.AgentEvent> get agentEvents => List.unmodifiable(_agentEvents);

  bool _isSendingMessage = false;
  bool get isSendingMessage => _isSendingMessage;

  String? _lastImportMessage;
  String? get lastImportMessage => _lastImportMessage;

  String? _activeConversationId;
  String? get activeConversationId => _activeConversationId;

  StreamSubscription<api.AgentEvent>? _chatSub;

  // ---- Draft 兼容（Agent 自主，无 draft） ----
  bool get isConfirmingDraft => false;
  Future<void> confirmDraft() async {}
  void cancelDraft() {}

  // ---- 数据 ----

  Future<void> refresh() async {
    try {
      final items = await client.getItems();
      final farm = await client.getFarmState();
      _snapshot = PlannerSnapshot(
        items: items.map(_toPlannerItem).toList(),
        farm: _toFarmState(farm),
        operations: const [],
      );
    } catch (e) {
      _lastImportMessage = '刷新失败：$e';
    }
    notifyListeners();
  }

  Future<void> complete(String id) async {
    try {
      await client.updateItem(
        id,
        const api.UpdateItemRequest(status: api.ItemStatus.completed),
      );
      await refresh();
    } catch (e) {
      _lastImportMessage = '完成失败：$e';
      notifyListeners();
    }
  }

  Future<void> undoLast() async {
    try {
      await client.undoLast();
      await refresh();
    } catch (e) {
      _lastImportMessage = '撤销失败：$e';
      notifyListeners();
    }
  }

  Future<void> importCalendar() async {
    // 后端通过 Agent 的 import_calendar tool 处理日历导入，无直接 REST 端点。
    _lastImportMessage = '日历导入请告诉小助手，例如“导入系统日历”。';
    notifyListeners();
  }

  // ---- 对话（SSE） ----

  Future<void> submitMessage(String message) async {
    final text = message.trim();
    if (text.isEmpty || _isSendingMessage) return;
    _appendMessage(role: ConversationRole.user, text: text);
    _isSendingMessage = true;
    _agentEvents.clear();
    notifyListeners();

    final buffer = StringBuffer();
    final completer = Completer<void>();
    late StreamSubscription<api.AgentEvent> sub;
    sub = client
        .chat(
          text,
          conversationId: _activeConversationId,
          timeZone: timeZone(),
        )
        .listen(
          (event) {
            _agentEvents.add(event);
            switch (event) {
              case api.MessageEvent():
                buffer.write(event.text);
              case api.DoneEvent():
                _activeConversationId = event.conversationId;
              case api.ErrorEvent():
                _lastImportMessage = 'Agent 出错：${event.message}';
              case api.ThinkingEvent():
              case api.ToolCallEvent():
              case api.ToolResultEvent():
                break;
            }
            notifyListeners();
          },
          onError: (Object e) {
            _appendMessage(
              role: ConversationRole.assistant,
              text: '我刚才没有处理成功，请换个说法再试一次。',
            );
            _lastImportMessage = '请求失败：$e';
            if (!completer.isCompleted) completer.complete();
          },
          onDone: () {
            final assistantText = buffer.toString().trim();
            _appendMessage(
              role: ConversationRole.assistant,
              text: assistantText.isEmpty ? '已完成。' : assistantText,
            );
            if (!completer.isCompleted) completer.complete();
          },
          cancelOnError: true,
        );
    _chatSub = sub;

    await completer.future;
    _isSendingMessage = false;
    _chatSub = null;
    // Agent 可能通过 tool 修改了数据，拉取最新快照。
    await refresh();
    notifyListeners();
  }

  /// 取消正在进行的流式对话。
  void cancelStreaming() {
    _chatSub?.cancel();
    _chatSub = null;
    if (_isSendingMessage) {
      _isSendingMessage = false;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _chatSub?.cancel();
    client.close();
    super.dispose();
  }

  // ---- helpers ----

  String _nextMessageId() =>
      'message-${now().microsecondsSinceEpoch}-${_messages.length}';

  void _appendMessage({
    required ConversationRole role,
    required String text,
  }) {
    _messages.add(
      ConversationMessage(
        id: _nextMessageId(),
        role: role,
        text: text,
        createdAt: now(),
        draft: null,
      ),
    );
  }

  static PlannerItem _toPlannerItem(api.ItemDto dto) => PlannerItem(
        id: dto.id,
        type: _toDomainType(dto.type),
        title: dto.title,
        scheduledAt: dto.scheduledAt,
        duration: dto.durationMinutes == null
            ? null
            : Duration(minutes: dto.durationMinutes!),
        timeZone: dto.timeZone,
        priority: dto.priority,
        recurrence: dto.recurrence,
        status: _toDomainStatus(dto.status),
        tags: dto.tags,
        createdAt: dto.createdAt,
        updatedAt: dto.updatedAt,
        sourceConversationId: dto.sourceConversationId,
        externalSourceId: dto.externalSourceId,
        externalEventId: dto.externalEventId,
        isReadOnly: dto.isReadOnly,
        lastImportedAt: dto.lastImportedAt,
        externalRemovedAt: dto.externalRemovedAt,
      );

  static ItemType _toDomainType(api.ItemType t) => switch (t) {
        api.ItemType.calendar => ItemType.calendar,
        api.ItemType.todo => ItemType.todo,
        api.ItemType.memo => ItemType.memo,
      };

  static ItemStatus _toDomainStatus(api.ItemStatus s) => switch (s) {
        api.ItemStatus.open => ItemStatus.open,
        api.ItemStatus.completed => ItemStatus.completed,
      };

  static FarmState _toFarmState(api.FarmStateDto dto) => FarmState(
        nutrients: dto.nutrients,
        growthStage: dto.growthStage,
        isVisible: dto.isVisible,
      );
}
