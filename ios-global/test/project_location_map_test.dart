import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/screens/projects/project_detail_screen.dart';

void main() {
  testWidgets('a project without coordinates does not draw a map', (t) async {
    await t.pumpWidget(const MaterialApp(home: ProjectDetailScreen(project: {'id': 'p', 'name': 'East'})));
    expect(find.byKey(const Key('projectLocationEmpty')), findsOneWidget);
  });
}
