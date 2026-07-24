import '../api/planner_api_client.dart';
import '../application/api_planner_controller.dart';

const _kApiBaseUrl =
    String.fromEnvironment('CLAUDIAN_API_BASE_URL', defaultValue: 'http://localhost:8000');

Future<ApiPlannerController> createPlannerController() async {
  final controller = ApiPlannerController(
    client: PlannerApiClient(baseUrl: _kApiBaseUrl),
    now: DateTime.now,
    timeZone: () => DateTime.now().timeZoneName,
  );
  await controller.refresh();
  return controller;
}
