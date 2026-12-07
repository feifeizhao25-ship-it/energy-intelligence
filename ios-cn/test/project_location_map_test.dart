import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/models/project.dart';
import 'package:energy_app/screens/projects/project_detail_screen.dart';
import 'package:energy_app/screens/projects/project_location_map.dart';

void main() {
  test('0,0 不算已保存的位置', () {
    expect(projectHasSavedLocation(0, 0), isFalse);
    expect(projectHasSavedLocation(30.27, 120.15), isTrue);
  });

  testWidgets('没有坐标时详情不画底图', (t) async {
    final project = Project(
      id: 'p1', userId: 'u', name: '甲', projectType: 'solar_pv', status: 'planning',
      lat: 0, lng: 0, address: '', province: '', capacityMw: 1, tags: const [], createdAt: DateTime.utc(2026, 1, 1),
    );
    await t.pumpWidget(MaterialApp(home: ProjectDetailScreen(project: project)));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('projectLocationEmpty')), findsOneWidget);
  });
}
