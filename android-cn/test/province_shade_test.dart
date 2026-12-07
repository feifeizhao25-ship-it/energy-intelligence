import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/resource/province_shade.dart';

void main() {
  test('样本里的省按辐照上色，没有的省不是 0', () {
    expect(sampleProvinceGhi['北京'], 1443.1);
    expect(sampleProvinceGhi['西藏'], 2082.6);
    expect(sampleProvinceGhi['重庆'], 1096.6);
    expect(provinceGhiShade('火星'), isNull);
    final tibet = provinceGhiShade('西藏')!;
    final chongqing = provinceGhiShade('重庆')!;
    expect(tibet, isNot(chongqing));
  });

  testWidgets('色块标出样本省，并说明不是行政区边界', (t) async {
    await t.pumpWidget(const MaterialApp(home: Scaffold(body: ProvinceShadeGrid())));
    expect(find.byKey(const Key('province-西藏')), findsOneWidget);
    expect(find.textContaining('不是行政区边界'), findsOneWidget);
    expect(find.text('火星'), findsNothing);
  });
}
