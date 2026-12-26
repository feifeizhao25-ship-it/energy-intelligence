import 'package:energy_app/theme/system_ui.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('浅色顶栏使用深色状态栏图标，深色顶栏使用浅色图标', () {
    final light = eiOverlayForSurface(lightSurface: true);
    expect(light.statusBarIconBrightness, Brightness.dark);
    expect(light.statusBarBrightness, Brightness.light);

    final dark = eiOverlayForSurface(lightSurface: false);
    expect(dark.statusBarIconBrightness, Brightness.light);
    expect(dark.statusBarBrightness, Brightness.dark);

    expect(eiDarkAppBarOverlay.statusBarIconBrightness, Brightness.light);
    expect(eiDarkAppBarOverlay.statusBarBrightness, Brightness.dark);
  });

  testWidgets('首页浅色背景外包一层深色状态栏样式', (t) async {
    await t.pumpWidget(
      MaterialApp(
        home: AnnotatedRegion<SystemUiOverlayStyle>(
          value: eiOverlayForBrightness(Brightness.light),
          child: const Scaffold(body: Text('新能源智库')),
        ),
      ),
    );
    final region = t.widget<AnnotatedRegion<SystemUiOverlayStyle>>(find.byType(AnnotatedRegion<SystemUiOverlayStyle>));
    expect(region.value.statusBarIconBrightness, Brightness.dark);
    expect(region.value.statusBarBrightness, Brightness.light);
  });
}
