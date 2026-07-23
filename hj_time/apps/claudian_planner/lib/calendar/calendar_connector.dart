import 'calendar_event.dart';

abstract class CalendarConnector {
  String get sourceId;

  Future<List<CalendarEvent>> events({
    required DateTime from,
    required DateTime to,
  });
}

class CalendarConnectorException implements Exception {
  CalendarConnectorException(this.message);
  final String message;

  @override
  String toString() => message;
}
