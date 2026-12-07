import 'package:energy_global_ios/screens/projects/project_compare.dart';
import 'package:energy_global_ios/screens/projects/projects_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('fewer than two projects does not invent a return', () {
    expect(compareSavedProjects(const []), isNull);
    expect(compareSavedProjects(const [{'name': 'Only'}]), isNull);
  });

  test('two projects compare saved fields and skip price and return', () {
    final lines = compareSavedProjects([
      {'name': 'East', 'technology': 'solar', 'capacity_kw': 100000, 'irr': 99, 'electricity_price': 80},
      {'name': 'West', 'status': 'draft'},
    ]);
    expect(lines, isNotNull);
    final text = lines!.map((line) => '${line.label}:${line.left}|${line.right}').join('\n');
    expect(text, contains('Name:East|West'));
    expect(text, contains('Capacity:100 MW|Not entered'));
    expect(text, isNot(contains('99')));
    expect(text, isNot(contains('80')));
    expect(text, isNot(contains('%')));
  });

  testWidgets('an empty project list says two projects are required', (tester) async {
    await tester.pumpWidget(MaterialApp(home: ProjectsScreen(loader: () async => [])));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('compareNeedsTwo')), findsOneWidget);
    expect(find.textContaining('%'), findsNothing);
  });
}
