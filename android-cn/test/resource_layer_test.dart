import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/resource/resource_layer.dart';

void main() {
  test('辐照和风速都来自样本，缺省省份不是 0', () {
    expect(sampleIrradiance['北京'], 1443.1);
    expect(sampleWind['北京'], 5.38);
    expect(layerShade(ResourceLayerKind.irradiance, '没有的省'), isNull);
    expect(layerShade(ResourceLayerKind.wind, '西藏'), isNot(layerShade(ResourceLayerKind.irradiance, '西藏')));
  });

  testWidgets('可以在辐照和风速图层之间切换', (t) async {
    await t.pumpWidget(const MaterialApp(home: Scaffold(body: SingleChildScrollView(child: ResourceLayerPanel()))));
    expect(find.byKey(const Key('layer-北京')), findsOneWidget);
    await t.tap(find.byKey(const Key('layerWind')));
    await t.pump();
    expect(find.byKey(const Key('layer-北京')), findsOneWidget);
    expect(find.textContaining('不是卫星实况'), findsOneWidget);
  });
}
