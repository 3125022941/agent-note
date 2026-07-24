/// Claudian 后端 API client：REST CRUD + SSE 聊天。
///
/// 对接 Python 后端 (app/routes/)。
/// baseUrl 默认 http://localhost:8000。
library;

import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'dtos.dart';
import 'sse_client.dart';

class PlannerApiClient {
  PlannerApiClient({
    required this.baseUrl,
    http.Client? httpClient,
  }) : _httpClient = httpClient ?? http.Client();

  final String baseUrl;
  final http.Client _httpClient;

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('$baseUrl$path').replace(queryParameters: query);

  Map<String, String> get _jsonHeaders => {'Content-Type': 'application/json'};

  // ---- 健康检查 ----

  Future<bool> health() async {
    try {
      final resp = await _httpClient.get(_uri('/health'));
      return resp.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  // ---- Items REST ----

  Future<List<ItemDto>> getItems({
    String? status,
    String? type,
    DateTime? dateFrom,
    DateTime? dateTo,
  }) async {
    final query = <String, String>{};
    if (status != null) query['status'] = status;
    if (type != null) query['type'] = type;
    if (dateFrom != null) query['date_from'] = dateFrom.toIso8601String();
    if (dateTo != null) query['date_to'] = dateTo.toIso8601String();
    final resp = await _httpClient.get(_uri('/items', query));
    _ensureOk(resp);
    final list = jsonDecode(resp.body) as List;
    return list
        .map((e) => ItemDto.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<ItemDto> createItem(CreateItemRequest req) async {
    final resp = await _httpClient.post(
      _uri('/items'),
      headers: _jsonHeaders,
      body: jsonEncode(req.toJson()),
    );
    _ensureOk(resp, expected: 201);
    return ItemDto.fromJson(jsonDecode(resp.body) as Map<String, dynamic>);
  }

  Future<ItemDto> updateItem(String id, UpdateItemRequest req) async {
    final resp = await _httpClient.patch(
      _uri('/items/$id'),
      headers: _jsonHeaders,
      body: jsonEncode(req.toJson()),
    );
    _ensureOk(resp);
    return ItemDto.fromJson(jsonDecode(resp.body) as Map<String, dynamic>);
  }

  Future<void> deleteItem(String id) async {
    final resp = await _httpClient.delete(_uri('/items/$id'));
    _ensureOk(resp);
  }

  Future<Map<String, dynamic>> undoLast() async {
    final resp = await _httpClient.post(_uri('/items/undo'));
    _ensureOk(resp);
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  // ---- Farm REST ----

  Future<FarmStateDto> getFarmState() async {
    final resp = await _httpClient.get(_uri('/farm'));
    _ensureOk(resp);
    return FarmStateDto.fromJson(jsonDecode(resp.body) as Map<String, dynamic>);
  }

  // ---- Config REST ----

  Future<Map<String, String>> getConfig() async {
    final resp = await _httpClient.get(_uri('/config'));
    _ensureOk(resp);
    final m = jsonDecode(resp.body) as Map<String, dynamic>;
    return m.map((k, v) => MapEntry(k, v.toString()));
  }

  Future<void> setConfig(String key, String value) async {
    final resp = await _httpClient.put(
      _uri('/config/$key'),
      headers: _jsonHeaders,
      body: jsonEncode({'value': value}),
    );
    _ensureOk(resp);
  }

  // ---- Conversations REST ----

  Future<List<ConversationDto>> getConversations() async {
    final resp = await _httpClient.get(_uri('/conversations'));
    _ensureOk(resp);
    final list = jsonDecode(resp.body) as List;
    return list
        .map((e) => ConversationDto.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<({ConversationDto conversation, List<ConversationMessageDto> messages})>
      getConversation(String id) async {
    final resp = await _httpClient.get(_uri('/conversations/$id'));
    _ensureOk(resp);
    final body = jsonDecode(resp.body) as Map<String, dynamic>;
    return (
      conversation: ConversationDto.fromJson(
          body['conversation'] as Map<String, dynamic>),
      messages: (body['messages'] as List)
          .map((e) => ConversationMessageDto.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }

  // ---- Chat SSE ----

  /// 流式聊天：发起 POST /chat，返回 AgentEvent 流。
  Stream<AgentEvent> chat(
    String message, {
    String? conversationId,
    String timeZone = 'Asia/Shanghai',
  }) {
    return postChatStream(
      Uri.parse('$baseUrl/chat'),
      message,
      conversationId: conversationId,
      timeZone: timeZone,
    );
  }

  void close() => _httpClient.close();

  void _ensureOk(http.Response resp, {int expected = 200}) {
    if (resp.statusCode != expected && resp.statusCode != 200) {
      throw ApiException(resp.statusCode, resp.body);
    }
  }
}

class ApiException implements Exception {
  const ApiException(this.statusCode, this.body);
  final int statusCode;
  final String body;

  @override
  String toString() => 'ApiException($statusCode): $body';
}
