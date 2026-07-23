import 'package:flutter/material.dart';

void main() => runApp(const ClaudianPlannerApp());

class ClaudianPlannerApp extends StatelessWidget {
  const ClaudianPlannerApp({super.key});

  @override
  Widget build(BuildContext context) => const MaterialApp(
    home: Scaffold(body: Center(child: Text('Today'))),
  );
}
