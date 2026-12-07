import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/resource/project_spread_screen.dart';
import 'package:energy_app/screens/resource/resource_map.dart';

void main() {
  test('没有坐标或 0,0 的项目不会被画出来', () {
    final points = projectMapPoints([
      {'id': 'a', 'name': '甲', 'lat': 31.2, 'lng': 121.5},
      {'id': 'b', 'name': '乙', 'lat': 0, 'lng': 0},
      {'id': 'c', 'name': '丙'},
      {'id': 'd', 'name': '丁', 'lat': 0, 'lng': 0, 'stations': [{'id': 's1', 'name': '一号电站', 'lat': 30.1, 'lng': 120.2}]},
    ]);
    expect(points.map((point) => point.id), ['a', 's1']);
    expect(points.first.label, '甲');
    expect(points.last.label, '一号电站');
  });

  testWidgets('没有带坐标的项目时只说明空状态', (t) async {
    await t.pumpWidget(MaterialApp(
      home: ProjectSpreadScreen(
        loader: () async => [
          {'id': 'b', 'name': '乙', 'lat': 0, 'lng': 0},
        ],
        statusLoader: () async => {
          'enabled': true,
          'provider': 'tencent',
          'template': 'https://rt{s}.map.gtimg.com/tile?z={z}&x={x}&y={y}',
          'approval_label': '审图号未配置',
        },
      ),
    ));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('projectSpreadNote')), findsOneWidget);
    expect(find.byKey(const Key('projectSpreadCount')), findsNothing);
  });

  testWidgets('已保存坐标的项目画在底图上', (t) async {
    await t.pumpWidget(MaterialApp(
      home: ProjectSpreadScreen(
        loader: () async => [
          {'id': 'a', 'name': '甲', 'lat': 31.2, 'lng': 121.5},
        ],
        statusLoader: () async => {
          'enabled': true,
          'provider': 'tencent',
          'template': 'https://rt{s}.map.gtimg.com/tile?z={z}&x={x}&y={y}',
          'approval_label': '审图号未配置',
        },
        tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)),
      ),
    ));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('projectPoint-a')), findsOneWidget);
    expect(find.text('1 个已保存位置'), findsOneWidget);
  });
}
