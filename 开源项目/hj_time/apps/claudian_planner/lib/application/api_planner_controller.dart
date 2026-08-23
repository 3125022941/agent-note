/// API 后端版 PlannerController：消费 REST + SSE。
///
/// - 数据源：Python 后端 REST（/items、/farm）。
/// - 对话：POST /chat SSE 流，实时产出 [api.AgentEvent]。
/// - Agent 完全自主：直接通过 tool 写入计划项。
library;

import 'dart:async';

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
  @override
  final DateTime Function() now;
  @override
  final String Function() timeZone;

  PlannerSnapshot _snapshot = PlannerSnapshot.empty();
  @override
  PlannerSnapshot get snapshot => _snapshot;

  final List<ConversationMessage> _messages = [];
  @override
  List<ConversationMessage> get messages => List.unmodifiable(_messages);

  /// 当前/最近一次 Agent 流式执行的事件序列，供对话页实时渲染。
  final List<api.AgentEvent> _agentEvents = [];
  List<api.AgentEvent> get agentEvents => List.unmodifiable(_agentEvents);

  bool _isSendingMessage = false;
  @override
  bool get isSendingMessage => _isSendingMessage;

  String? _lastImportMessage;
  @override
  String? get lastImportMessage => _lastImportMessage;

  String? _activeConversationId;
  String? get activeConversationId => _activeConversationId;

  StreamSubscription<api.AgentEvent>? _chatSub;

  // ---- 周视图 ----

  List<PlannerItem> _weekItems = [];
  @override
  List<PlannerItem> get weekItems => List.unmodifiable(_weekItems);

  // ---- 月视图 ----

  List<PlannerItem> _monthItems = [];
  @override
  List<PlannerItem> get monthItems => List.unmodifiable(_monthItems);

  List<api.HeatmapPointDto> _heatmap = [];
  @override
  List<api.HeatmapPointDto> get heatmap => List.unmodifiable(_heatmap);

  /// 月视图点击某日展开的 items，key = "YYYY-MM-DD"。
  final Map<String, List<PlannerItem>> _monthDayItems = {};
  @override
  Map<String, List<PlannerItem>> get monthDayItems =>
      Map.unmodifiable(_monthDayItems);

  DateTime? _selectedMonthDay;
  @override
  DateTime? get selectedMonthDay => _selectedMonthDay;

  // ---- 主动消息轮询 ----

  Timer? _proactivePollTimer;
  int _unreadProactiveCount = 0;
  @override
  int get unreadProactiveCount => _unreadProactiveCount;

  String? _lastProactiveMessageId;

  /// 当日 daily conversation 的主动消息（对话页顶部展示）。
  List<ConversationMessage> _proactiveMessages = [];
  @override
  List<ConversationMessage> get proactiveMessages =>
      List.unmodifiable(_proactiveMessages);

  /// 看板视图模式：0=今日 / 1=周 / 2=月。
  int _boardViewMode = 0;
  @override
  int get boardViewMode => _boardViewMode;
  @override
  set boardViewMode(int v) {
    if (_boardViewMode == v) return;
    _boardViewMode = v;
    notifyListeners();
  }

  // ---- 数据 ----

  @override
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

  /// 加载本周（周一→周日）items。
  @override
  Future<void> refreshWeek() async {
    try {
      final now = this.now();
      // weekday: 周一=1 ... 周日=7
      final weekStart = DateTime(now.year, now.month, now.day)
          .subtract(Duration(days: now.weekday - 1));
      final weekEnd = weekStart.add(const Duration(days: 7));
      final dtos = await client.getItems(dateFrom: weekStart, dateTo: weekEnd);
      _weekItems = dtos.map(_toPlannerItem).toList();
    } catch (e) {
      _lastImportMessage = '加载周视图失败：$e';
    }
    notifyListeners();
  }

  /// 加载本月（1 日→月末）items + 热力图。
  @override
  Future<void> refreshMonth() async {
    try {
      final now = this.now();
      final monthStart = DateTime(now.year, now.month, 1);
      final monthEnd = DateTime(now.year, now.month + 1, 1);
      final futures = await Future.wait([
        client.getItems(dateFrom: monthStart, dateTo: monthEnd),
        client.getHeatmap(dateFrom: monthStart, dateTo: monthEnd),
      ]);
      final itemDtos = futures[0] as List<api.ItemDto>;
      final heatmapList = futures[1] as List<api.HeatmapPointDto>;
      _monthItems = itemDtos.map(_toPlannerItem).toList();
      _heatmap = heatmapList;
      _monthDayItems.clear();
      _selectedMonthDay = null;
    } catch (e) {
      _lastImportMessage = '加载月视图失败：$e';
    }
    notifyListeners();
  }

  /// 月视图点击某日展开。加载单日 items 并缓存。
  @override
  Future<void> loadDayItems(DateTime date) async {
    final key = _dateKey(date);
    if (_selectedMonthDay == date && _monthDayItems.containsKey(key)) {
      // 再次点击同一日 → 收起
      _selectedMonthDay = null;
      notifyListeners();
      return;
    }
    try {
      final dayStart = DateTime(date.year, date.month, date.day);
      final dayEnd = dayStart.add(const Duration(days: 1));
      final dtos = await client.getItems(dateFrom: dayStart, dateTo: dayEnd);
      _monthDayItems[key] = dtos.map(_toPlannerItem).toList();
      _selectedMonthDay = date;
    } catch (e) {
      _lastImportMessage = '加载当日 items 失败：$e';
    }
    notifyListeners();
  }

  /// 月视图下完成 item 后刷新。
  Future<void> _refreshMonthAfterComplete() async {
    if (_boardViewMode == 2) {
      await refreshMonth();
    } else if (_boardViewMode == 1) {
      await refreshWeek();
    }
  }

  static String _dateKey(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  // ---- 主动消息轮询 ----

  /// 启动 60s 轮询。立即拉一次。
  @override
  void startProactivePolling() {
    _proactivePollTimer?.cancel();
    _proactivePollTimer = Timer.periodic(
      const Duration(seconds: 60),
      (_) => _pollProactive(),
    );
    _pollProactive();
  }

  /// 拉取当日 daily conversation 消息（用于对话页顶部展示）。
  @override
  Future<void> loadDailyConversation() async {
    try {
      final today = now();
      final result = await client.getDailyConversation(today);
      if (result != null) {
        _proactiveMessages = result.messages
            .where((m) => m.role == 'assistant')
            .map((m) => ConversationMessage(
                  id: m.id,
                  role: ConversationRole.assistant,
                  text: m.content,
                  createdAt: m.createdAt,
                  isProactive: true,
                ))
            .toList();
        // 同步 lastProactiveMessageId 避免重复计未读
        if (_proactiveMessages.isNotEmpty) {
          _lastProactiveMessageId = _proactiveMessages.last.id;
        }
      } else {
        _proactiveMessages = [];
      }
    } catch (_) {
      // 静默失败，不打扰用户
    }
    notifyListeners();
  }

  Future<void> _pollProactive() async {
    try {
      final result = await client.getUnread(sinceMessageId: _lastProactiveMessageId);
      if (result.count > 0) {
        _unreadProactiveCount += result.count;
        if (result.latestMessageId != null) {
          _lastProactiveMessageId = result.latestMessageId;
        }
        // 同步拉取 daily conversation 更新展示
        await loadDailyConversation();
      }
    } catch (_) {
      // 静默失败
    }
    notifyListeners();
  }

  @override
  void markProactiveRead() {
    if (_unreadProactiveCount == 0) return;
    _unreadProactiveCount = 0;
    notifyListeners();
  }

  /// App 退到后台时暂停轮询。
  @override
  void pauseProactivePolling() {
    _proactivePollTimer?.cancel();
    _proactivePollTimer = null;
  }

  /// App 恢复前台时立即拉一次并恢复轮询。
  @override
  void resumeProactivePolling() {
    startProactivePolling();
  }

  @override
  Future<void> complete(String id) async {
    try {
      await client.updateItem(
        id,
        const api.UpdateItemRequest(status: api.ItemStatus.completed),
      );
      await refresh();
      // 周月视图同步刷新（热力图颜色变化）
      await _refreshMonthAfterComplete();
    } catch (e) {
      _lastImportMessage = '完成失败：$e';
      notifyListeners();
    }
  }

  @override
  Future<void> undoLast() async {
    try {
      await client.undoLast();
      await refresh();
    } catch (e) {
      _lastImportMessage = '撤销失败：$e';
      notifyListeners();
    }
  }

  @override
  Future<void> importCalendar() async {
    // 后端通过 Agent 的 import_calendar tool 处理日历导入，无直接 REST 端点。
    _lastImportMessage = '日历导入请告诉小助手，例如“导入系统日历”。';
    notifyListeners();
  }

  // ---- 对话（SSE） ----

  @override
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
    _proactivePollTimer?.cancel();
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
