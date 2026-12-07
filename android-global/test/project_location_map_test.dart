import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global/screens/projects/project_detail_screen.dart';

void main() {
  testWidgets('a project without coordinates does not draw a map', (t) async {
    await t.pumpWidget(const MaterialApp(home: ProjectDetailScreen(project: {'id': 'p', 'name': 'East'})));
    expect(find.byKey(const Key('projectLocationEmpty')), findsOneWidget);
    expect(find.byKey(const Key('interactiveMap')), findsNothing);
  });

  testWidgets('a saved coordinate is shown on the location map', (t) async {
    await t.pumpWidget(const MaterialApp(home: ProjectDetailScreen(project: {
      'id': 'p',
      'name': 'East',
      'lat': 39.8,
      'lng': -98.5,
    })));
    await t.pump();
    expect(find.byKey(const Key('projectLocationMap')), findsOneWidget);
    expect(find.byKey(const Key('interactiveMap')), findsOneWidget);
  });
}
