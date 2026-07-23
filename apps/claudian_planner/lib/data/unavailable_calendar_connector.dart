import '../calendar/calendar_connector.dart';
import '../calendar/calendar_event.dart';

class UnavailableCalendarConnector implements CalendarConnector {
  const UnavailableCalendarConnector({
    this.sourceId = 'system-calendar',
    this.message = '当前平台暂未启用系统日历读取，你仍可手动创建日程。',
  });

  @override
  final String sourceId;
  final String message;

  @override
  Future<List<CalendarEvent>> events({
    required DateTime from,
    required DateTime to,
  }) async {
    throw CalendarConnectorException(message);
  }
}
