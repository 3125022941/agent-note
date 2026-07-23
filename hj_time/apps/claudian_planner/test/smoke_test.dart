import 'package:claudian_planner/main.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('renders the Claudian Planner application', (tester) async {
    await tester.pumpWidget(const ClaudianPlannerApp());
    expect(find.text('Today'), findsOneWidget);
  });
}
