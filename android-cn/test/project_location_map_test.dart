import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/models/project.dart';
import 'package:energy_app/screens/projects/project_detail_screen.dart';
import 'package:energy_app/screens/projects/project_location_map.dart';

Project _project({required double lat, required double lng}) {
  return Project(
    id: 'p1',
    userId: 'u',
    name: '甲',
    projectType: 'solar_pv',
    status: 'planning',
    lat: lat,
    lng: lng,
    address: '杭州',
    province: '浙江',
    capacityMw: 10,
    tags: const [],
    createdAt: DateTime.utc(2026, 1, 1),
  );
}

void main() {
  test('0,0 不算已保存的位置', () {
    expect(projectHasSavedLocation(0, 0), isFalse);
    expect(projectHasSavedLocation(30.27, 120.15), isTrue);
  });

  testWidgets('没有坐标时详情不画底图', (t) async {
    await t.pumpWidget(MaterialApp(home: ProjectDetailScreen(project: _project(lat: 0, lng: 0))));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('projectLocationEmpty')), findsOneWidget);
    expect(find.byKey(const Key('resourceMapFrame')), findsNothing);
  });

  testWidgets('有坐标时详情显示位置图', (t) async {
    await t.pumpWidget(MaterialApp(
      home: ProjectDetailScreen(
        project: _project(lat: 30.27, lng: 120.15),
        mapStatusLoader: () async => {
          'enabled': true,
          'provider': 'tencent',
          'template': 'https://rt{s}.map.gtimg.com/tile?z={z}&x={x}&y={y}',
          'approval_label': '审图号未配置',
        },
        tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)),
      ),
    ));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('projectLocationMap')), findsOneWidget);
    expect(find.byKey(const Key('resourceMapFrame')), findsOneWidget);
    expect(find.textContaining('key='), findsNothing);
  });
}
