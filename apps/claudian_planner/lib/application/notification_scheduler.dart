import '../domain/item.dart';

abstract class NotificationGateway {
  Future<void> schedule({
    required int id,
    required DateTime at,
    required String title,
    required String body,
  });
  Future<void> cancel(int id);
}

class NotificationScheduler {
  const NotificationScheduler({required this.gateway, required this.now});
  final NotificationGateway gateway;
  final DateTime Function() now;

  Future<void> schedule(PlannerItem item) async {
    final at = item.scheduledAt;
    if (at == null || !at.isAfter(now())) return;
    await gateway.schedule(
      id: _id(item.id),
      at: at,
      title: 'Claudian 提醒',
      body: item.title,
    );
  }

  Future<void> cancel(String itemId) => gateway.cancel(_id(itemId));

  int _id(String value) {
    var hash = 0x811c9dc5;
    for (final codeUnit in value.codeUnits) {
      hash = (hash ^ codeUnit) * 0x01000193;
    }
    return hash & 0x7fffffff;
  }
}
