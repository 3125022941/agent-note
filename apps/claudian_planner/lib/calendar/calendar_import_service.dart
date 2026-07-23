import '../domain/item.dart';
import '../domain/operation.dart';
import '../domain/planner_repository.dart';
import 'calendar_connector.dart';
import 'calendar_event.dart';

class ImportSummary {
  const ImportSummary({
    required this.added,
    required this.updated,
    required this.removed,
    required this.skipped,
    this.errorMessage,
  });

  final int added;
  final int updated;
  final int removed;
  final int skipped;
  final String? errorMessage;

  bool get succeeded => errorMessage == null;
}

class CalendarImportService {
  CalendarImportService({
    required this.repository,
    required this.connector,
    required this.now,
    required this.nextOperationId,
  });

  final PlannerRepository repository;
  final CalendarConnector connector;
  final DateTime Function() now;
  final String Function() nextOperationId;

  Future<ImportSummary> importRange({
    required DateTime from,
    required DateTime to,
  }) async {
    final List<CalendarEvent> events;
    try {
      events = await connector.events(from: from, to: to);
    } on CalendarConnectorException catch (error) {
      return ImportSummary(
        added: 0,
        updated: 0,
        removed: 0,
        skipped: 0,
        errorMessage: error.message,
      );
    }

    final importedAt = now();
    final before = await repository.load();
    final items = [...before.items];
    final seenKeys = <String>{};
    var added = 0;
    var updated = 0;
    var skipped = 0;

    for (final event in events) {
      if (event.id.trim().isEmpty || event.title.trim().isEmpty) {
        skipped += 1;
        continue;
      }
      final key = '${connector.sourceId}:${event.id}';
      seenKeys.add(key);
      final index = items.indexWhere((item) => item.externalKey == key);
      final duration = event.endsAt == null
          ? null
          : event.endsAt!.difference(event.startsAt);
      if (index == -1) {
        added += 1;
        items.add(
          PlannerItem(
            id: '${connector.sourceId}-${event.id}',
            type: ItemType.calendar,
            title: event.title,
            scheduledAt: event.startsAt,
            duration: duration,
            timeZone: event.timeZone,
            priority: null,
            recurrence: null,
            status: ItemStatus.open,
            tags: const ['external-calendar'],
            createdAt: importedAt,
            updatedAt: importedAt,
            sourceConversationId: null,
            externalSourceId: connector.sourceId,
            externalEventId: event.id,
            isReadOnly: true,
            lastImportedAt: importedAt,
          ),
        );
      } else {
        final existing = items[index];
        final changed =
            existing.title != event.title ||
            existing.scheduledAt != event.startsAt ||
            existing.duration != duration ||
            existing.timeZone != event.timeZone ||
            existing.externalRemovedAt != null;
        if (changed) updated += 1;
        items[index] = existing.copyWith(
          title: event.title,
          scheduledAt: event.startsAt,
          duration: duration,
          clearDuration: duration == null,
          timeZone: event.timeZone,
          isReadOnly: true,
          updatedAt: importedAt,
          lastImportedAt: importedAt,
          clearExternalRemovedAt: true,
        );
      }
    }

    var removed = 0;
    for (var index = 0; index < items.length; index += 1) {
      final item = items[index];
      if (item.externalSourceId == connector.sourceId &&
          item.externalKey != null &&
          !seenKeys.contains(item.externalKey) &&
          item.externalRemovedAt == null) {
        removed += 1;
        items[index] = item.copyWith(
          externalRemovedAt: importedAt,
          updatedAt: importedAt,
        );
      }
    }

    final changed = before.copyWith(items: items);
    if (added + updated + removed > 0) {
      final operation = OperationRecord(
        id: nextOperationId(),
        kind: OperationKind.importCalendar,
        createdAt: importedAt,
        before: before.toJson(includeOperations: false),
        after: changed.toJson(includeOperations: false),
      );
      await repository.save(
        changed.copyWith(operations: [...before.operations, operation]),
      );
    } else {
      await repository.save(changed);
    }
    return ImportSummary(
      added: added,
      updated: updated,
      removed: removed,
      skipped: skipped,
    );
  }
}
