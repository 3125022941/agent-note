import 'dart:async';

import 'package:claudian_planner/api/dtos.dart' as api;
import 'package:claudian_planner/api/planner_api_client.dart';
import 'package:claudian_planner/application/api_planner_controller.dart';
import 'package:flutter_test/flutter_test.dart';

api.ItemDto _itemDto({
  String id = 'item-1',
  String title = '买菜',
  api.ItemType type = api.ItemType.todo,
  api.ItemStatus status = api.ItemStatus.open,
  api.ItemSource source = api.ItemSource.user,
}) {
  final now = DateTime(2026, 7, 24, 10, 0);
  return api.ItemDto(
    id: id,
    type: type,
    title: title,
    status: status,
    source: source,
    tags: const [],
    createdAt: now,
    updatedAt: now,
    isReadOnly: false,
  );
}

/// 假 API client：绕过真实网络，直接返回预设数据与事件流。
class _FakeApiClient extends PlannerApiClient {
  _FakeApiClient({
    required this.chatStream,
    this.items = const [],
    this.farm,
    this.updatedItem,
  }) : super(baseUrl: 'http://test');

  Stream<api.AgentEvent> chatStream;
  List<api.ItemDto> items;
  api.FarmStateDto? farm;
  api.ItemDto? updatedItem;

  api.UpdateItemRequest? lastUpdate;

  @override
  Future<List<api.ItemDto>> getItems({
    String? status,
    String? type,
    DateTime? dateFrom,
    DateTime? dateTo,
  }) async =>
      items;

  @override
  Future<api.FarmStateDto> getFarmState() async =>
      farm ??
      const api.FarmStateDto(nutrients: 0, growthStage: 0, isVisible: true);

  @override
  Future<api.ItemDto> updateItem(String id, api.UpdateItemRequest req) async {
    lastUpdate = req;
    return updatedItem ??
        _itemDto(id: id, status: req.status ?? api.ItemStatus.open);
  }

  @override
  Future<Map<String, dynamic>> undoLast() async => {'status': 'undone'};

  @override
  Stream<api.AgentEvent> chat(
    String message, {
    String? conversationId,
    String timeZone = 'Asia/Shanghai',
  }) =>
      chatStream;

  @override
  void close() {}
}

void main() {
  group('ApiPlannerController', () {
    test('refresh maps items and farm into snapshot', () async {
      final fake = _FakeApiClient(
        chatStream: const Stream.empty(),
        items: [_itemDto(id: 'a'), _itemDto(id: 'b', title: '开会')],
        farm: const api.FarmStateDto(
            nutrients: 2, growthStage: 1, isVisible: true),
      );
      final controller = ApiPlannerController(
        client: fake,
        now: () => DateTime(2026, 7, 24, 10, 0),
        timeZone: () => 'Asia/Shanghai',
      );

      await controller.refresh();

      expect(controller.snapshot.items, hasLength(2));
      expect(controller.snapshot.items.first.id, 'a');
      expect(controller.snapshot.farm.nutrients, 2);
      expect(controller.snapshot.farm.growthStage, 1);
    });

    test('complete sends completed status via REST', () async {
      final fake = _FakeApiClient(
        chatStream: const Stream.empty(),
        items: [_itemDto(id: 'item-1', status: api.ItemStatus.open)],
      );
      final controller = ApiPlannerController(
        client: fake,
        now: () => DateTime(2026, 7, 24, 10, 0),
        timeZone: () => 'Asia/Shanghai',
      );
      await controller.refresh();

      await controller.complete('item-1');

      expect(fake.lastUpdate?.status, api.ItemStatus.completed);
    });

    test('submitMessage streams agent events into messages and refreshes',
        () async {
      final events = Stream<api.AgentEvent>.fromIterable([
        const api.ThinkingEvent('分析中'),
        api.ToolCallEvent('create_item', {'title': '买菜'}),
        api.ToolResultEvent('create_item', {'ok': true}),
        const api.MessageEvent('已为你创建买菜。'),
        const api.DoneEvent('conv-42'),
      ]);
      final fake = _FakeApiClient(
        chatStream: events,
        items: [_itemDto(id: 'item-1', title: '买菜', status: api.ItemStatus.open)],
      );
      final controller = ApiPlannerController(
        client: fake,
        now: () => DateTime(2026, 7, 24, 10, 0),
        timeZone: () => 'Asia/Shanghai',
      );
      await controller.refresh();

      await controller.submitMessage('帮我加个买菜');

      expect(controller.isSendingMessage, isFalse);
      expect(controller.activeConversationId, 'conv-42');
      // 用户消息 + 助手收尾消息
      expect(controller.messages, hasLength(2));
      expect(controller.messages.first.text, '帮我加个买菜');
      expect(controller.messages.last.text, '已为你创建买菜。');
      // Agent 事件被记录
      expect(controller.agentEvents, hasLength(5));
      expect(controller.agentEvents.first, isA<api.ThinkingEvent>());
      // 流结束后刷新了快照
      expect(controller.snapshot.items, hasLength(1));
      expect(controller.snapshot.items.first.title, '买菜');
    });

    test('submitMessage surfaces error event without throwing', () async {
      final events = Stream<api.AgentEvent>.fromIterable([
        const api.ErrorEvent('LLM 不可用'),
        const api.DoneEvent(''),
      ]);
      final fake = _FakeApiClient(chatStream: events);
      final controller = ApiPlannerController(
        client: fake,
        now: () => DateTime(2026, 7, 24, 10, 0),
        timeZone: () => 'Asia/Shanghai',
      );
      await controller.refresh();

      await controller.submitMessage('随便');

      expect(controller.isSendingMessage, isFalse);
      expect(controller.lastImportMessage, contains('LLM 不可用'));
      // 没有 message 事件时，助手收尾消息走默认文案
      expect(controller.messages.last.text, '已完成。');
    });

    test('confirmDraft / cancelDraft are no-ops for the autonomous agent',
        () async {
      final fake = _FakeApiClient(chatStream: const Stream.empty());
      final controller = ApiPlannerController(
        client: fake,
        now: () => DateTime(2026, 7, 24, 10, 0),
        timeZone: () => 'Asia/Shanghai',
      );
      expect(controller.isConfirmingDraft, isFalse);
      await controller.confirmDraft();
      controller.cancelDraft();
    });
  });
}
