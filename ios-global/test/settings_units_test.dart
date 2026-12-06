import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:energy_global_ios/screens/settings/settings_screen.dart';
import 'package:energy_global_ios/services/display_units.dart';

void main() {
  testWidgets('temperature and area switches start metric and persist', (t) async {
    SharedPreferences.setMockInitialValues({});
    DisplayUnits.current.value = DisplayUnits();
    await t.pumpWidget(MaterialApp(home: SettingsScreen(meLoader: () async => {})));
    await t.pumpAndSettle();
    await t.ensureVisible(find.byKey(const Key('unitFahrenheit'), skipOffstage: false));
    await t.pumpAndSettle();
    expect(find.text('Celsius (°C)'), findsOneWidget);
    expect(find.text('Square metres (m²)'), findsOneWidget);
    await t.tap(find.byKey(const Key('unitFahrenheit')));
    await t.ensureVisible(find.byKey(const Key('unitSquareFeet'), skipOffstage: false));
    await t.tap(find.byKey(const Key('unitSquareFeet')));
    await t.pumpAndSettle();

    expect(find.text('Fahrenheit (°F)'), findsOneWidget);
    expect(find.text('Square feet (ft²)'), findsOneWidget);
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getBool(DisplayUnits.tempKey), isTrue);
    expect(prefs.getBool(DisplayUnits.areaKey), isTrue);
    expect(DisplayUnits.current.value.temperature(0), '32.0 °F');
    expect(DisplayUnits.current.value.irradiancePerYear(10.76391041671), '1.00 kWh/ft²/year');
  });
}
