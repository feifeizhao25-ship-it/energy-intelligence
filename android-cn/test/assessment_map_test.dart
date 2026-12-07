import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/resource/assessment_map_picker.dart';
import 'package:energy_app/screens/resource/solar_resource_screen.dart';

const _template = 'https://rt{s}.map.gtimg.com/tile?z={z}&x={x}&y={y}&styleid=1';

void main() {
  testWidgets('没有密钥时评估页不画底图', (t) async {
    final lat = TextEditingController();
    final lng = TextEditingController();
    await t.pumpWidget(MaterialApp(
      home: Scaffold(
        body: AssessmentMapPicker(
          latController: lat,
          lngController: lng,
          statusLoader: () async => {
            'enabled': false,
            'provider': 'tencent',
            'reason': 'key-unset',
            'template': '',
            'approval_label': '审图号未配置',
          },
        ),
      ),
    ));
    await t.pumpAndSettle();
    expect(find.text('地图未配置密钥，暂不显示底图'), findsOneWidget);
    expect(find.byKey(const Key('resourceMapFrame')), findsNothing);
    expect(find.text('审图号未配置'), findsOneWidget);
  });

  testWidgets('光伏评估页带上选点底图', (t) async {
    await t.pumpWidget(MaterialApp(
      home: SolarResourceScreen(
        mapStatusLoader: () async => {
          'enabled': true,
          'provider': 'tencent',
          'reason': '',
          'template': _template,
          'approval_label': '审图号未配置',
        },
        tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)),
      ),
    ));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('assessmentMap')), findsOneWidget);
    expect(find.byKey(const Key('resourceMapFrame')), findsOneWidget);
    expect(find.textContaining('key='), findsNothing);
  });

  testWidgets('在底图上点一下会写入经纬度', (t) async {
    final lat = TextEditingController();
    final lng = TextEditingController();
    await t.pumpWidget(MaterialApp(
      home: Scaffold(
        body: AssessmentMapPicker(
          latController: lat,
          lngController: lng,
          statusLoader: () async => {
            'enabled': true,
            'provider': 'tencent',
            'reason': '',
            'template': _template,
            'approval_label': '审图号未配置',
          },
          tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)),
        ),
      ),
    ));
    await t.pumpAndSettle();
    final gesture = find.byKey(const Key('resourceMapGesture'));
    await t.tapAt(t.getCenter(gesture) + const Offset(24, 8));
    await t.pump();
    expect(lat.text, isNotEmpty);
    expect(lng.text, isNotEmpty);
  });
}
