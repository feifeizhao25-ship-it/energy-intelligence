import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/resource/resource_map.dart';
import 'package:energy_app/screens/resource/resource_screen.dart';

const _tencentTemplate = 'https://rt{s}.map.gtimg.com/tile?z={z}&x={x}&y={y}&styleid=1&scene=0&version=247';

void main() {
  test('拖动地图会移动中心点', () {
    final next = resourceShift(35, 105, 6, 256, 0);
    expect(next.lng, isNot(closeTo(105, 0.01)));
    expect(next.lat, closeTo(35, 1));
  });

  test('瓦片地址来自模板，不写入密钥', () {
    final url = resourceTileUrl(_tencentTemplate, 'tencent', 6, 52, 24);
    expect(url, contains('z=6'));
    expect(url, contains('x=52'));
    expect(url, contains('y=39'));
    expect(url, isNot(contains('y=24')));
    expect(url, isNot(contains('key=')));
    expect(url, isNot(contains('secret')));
    final tiles = resourceTileLayout(
      template: _tencentTemplate,
      provider: 'tencent',
      lat: 39.9,
      lng: 116.4,
    );
    expect(tiles, isNotEmpty);
    expect(tiles.every((tile) => !tile.url.contains('secret')), isTrue);
  });

  test('腾讯瓦片按 TMS 翻转 Y，北京上海苏州对齐北半球底图', () {
    expect(resourceTileRequestY('tencent', 6, 24), 39);
    expect(resourceTileRequestY('amap', 6, 24), 24);
    expect(resourceTileRequestY('tianditu', 6, 24, tms: true), 39);
    final beijing = resourceTileLayout(
      template: _tencentTemplate,
      provider: 'tencent',
      lat: 39.9,
      lng: 116.4,
    );
    expect(beijing.any((tile) => tile.url.contains('x=52') && tile.url.contains('y=39')), isTrue);
    expect(beijing.any((tile) => tile.url.contains('y=24')), isFalse);
    final shanghai = resourceTileUrl(_tencentTemplate, 'tencent', 6, 53, 26);
    final suzhou = resourceTileUrl(_tencentTemplate, 'tencent', 6, 53, 26);
    expect(shanghai, contains('y=37'));
    expect(suzhou, contains('y=37'));
    final parsed = ResourceMapStatus.fromJson({
      'enabled': true,
      'provider': 'tencent',
      'reason': '',
      'template': _tencentTemplate,
      'scheme': 'tms',
      'tms': true,
      'approval_label': '审图号未配置',
    });
    expect(parsed.tms, isTrue);
  });

  testWidgets('地图本身可以拖动，并保留选点标记', (t) async {
    await t.pumpWidget(MaterialApp(
      home: Scaffold(
        body: ResourceMapFrame(
          status: const ResourceMapStatus(
            enabled: true,
            provider: 'tencent',
            reason: '',
            template: _tencentTemplate,
            approvalLabel: '审图号未配置',
          ),
          lat: 35,
          lng: 105,
          tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)),
        ),
      ),
    ));
    await t.drag(find.byKey(const Key('resourceMapGesture')), const Offset(40, 0));
    await t.pump();
    expect(find.byKey(const Key('resourceMapMarker')), findsOneWidget);
    expect(find.byTooltip('放大'), findsOneWidget);
  });

  testWidgets('未配置密钥时说明原因，并保留经纬度', (t) async {
    await t.pumpWidget(MaterialApp(
      home: ResourceScreen(
        mapStatusLoader: () async => {
          'enabled': false,
          'provider': 'tencent',
          'reason': 'key-unset',
          'approval_label': '审图号未配置',
        },
      ),
    ));
    await t.pumpAndSettle();
    expect(find.text('地图未配置密钥，暂不显示底图'), findsOneWidget);
    expect(find.text('审图号未配置'), findsOneWidget);
    expect(find.byKey(const Key('resourceMapFrame')), findsNothing);
    expect(find.byKey(const Key('resourceLat')), findsOneWidget);
    expect(find.byKey(const Key('resourceLng')), findsOneWidget);
    expect(find.byKey(const Key('resourcePlaceSearch')), findsOneWidget);
    await t.enterText(find.byKey(const Key('resourceLat')), '39.9');
    await t.enterText(find.byKey(const Key('resourceLng')), '116.4');
    await t.pump();
    expect(find.text('地图未配置密钥，暂不显示底图'), findsOneWidget);
    expect(find.byKey(const Key('resourceLat')), findsOneWidget);
  });

  testWidgets('已配置时展示底图，审图号仍用接口原文', (t) async {
    final urls = <String>[];
    await t.pumpWidget(MaterialApp(
      home: ResourceScreen(
        mapStatusLoader: () async => {
          'enabled': true,
          'provider': 'tencent',
          'reason': '',
          'template': _tencentTemplate,
          'approval_label': '审图号未配置',
        },
        tileBuilder: (url) {
          urls.add(url);
          return const SizedBox.shrink();
        },
        layersLoader: () async => {
          'points': [
            {'province': '北京', 'city': '北京', 'lat': 39.9, 'lng': 116.41, 'ghi_annual': 1443.1, 'mean_wind_100m': 5.38},
          ],
          'ghi_min': 1200,
          'ghi_max': 2000,
          'wind_min': 3,
          'wind_max': 8,
          'survey_note': '参考级数据，非现场勘测',
          'source': '离线样本：NASA POWER 气候态月均值（省会坐标点）',
        },
        projectsLoader: () async => [
          {'name': '南京光伏电站', 'lat': 32.06, 'lng': 118.79},
        ],
      ),
    ));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('resourceMapFrame')), findsOneWidget);
    expect(find.text('地图未配置密钥，暂不显示底图'), findsNothing);
    expect(find.text('审图号未配置'), findsOneWidget);
    expect(find.byKey(const Key('resourceLat')), findsOneWidget);
    expect(urls, isNotEmpty);
    expect(urls.every((url) => url.contains('map.gtimg.com') && !url.contains('key=')), isTrue);
    expect(urls.any((url) => url.contains('y=24')), isFalse);
    expect(find.byKey(const Key('resourceMapGesture')), findsOneWidget);
    expect(find.byTooltip('放大'), findsOneWidget);
    expect(find.byKey(const Key('resourceLayerSolar')), findsOneWidget);
    expect(find.textContaining('非现场勘测'), findsWidgets);
    expect(find.text('电网接入与用地：暂无合规数据源'), findsOneWidget);
  });

  testWidgets('搜索地点走注入的后端代理结果并同步经纬度', (t) async {
    await t.pumpWidget(MaterialApp(
      home: ResourceScreen(
        mapStatusLoader: () async => {
          'enabled': true,
          'provider': 'tencent',
          'reason': '',
          'template': _tencentTemplate,
          'approval_label': '审图号未配置',
        },
        tileBuilder: (_) => const SizedBox.shrink(),
        geocoder: (address) async => {'lat': 32.06, 'lng': 118.79, 'name': '江苏省南京市'},
      ),
    ));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const Key('resourcePlaceSearch')), '南京');
    await t.tap(find.byKey(const Key('resourcePlaceSearchButton')));
    await t.pumpAndSettle();
    expect(find.text('江苏省南京市'), findsOneWidget);
    expect(find.widgetWithText(TextField, '32.0600'), findsOneWidget);
  });

  testWidgets('接口失败时保留经纬度，并说明地图暂时不可用', (t) async {
    await t.pumpWidget(MaterialApp(
      home: ResourceScreen(mapStatusLoader: () async => throw Exception('down')),
    ));
    await t.pumpAndSettle();
    expect(find.text('地图配置暂时不可用'), findsOneWidget);
    expect(find.text('审图号未配置'), findsOneWidget);
    expect(find.byKey(const Key('resourceLat')), findsOneWidget);
    expect(find.byKey(const Key('resourceLng')), findsOneWidget);
  });
}
