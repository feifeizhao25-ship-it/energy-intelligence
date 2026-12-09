import 'package:energy_global/screens/finance/solar_finance_screen.dart';
import 'package:energy_global/screens/finance/wind_finance_screen.dart';
import 'package:energy_global/services/api_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a missing price or irradiance is not replaced with a sample', () {
    expect(solarFinanceBodyFromLegacy({}), isNull);
    final body = solarFinanceBodyFromLegacy({
      'capacityMw': 1,
      'capexTotal': 1000000,
      'opexAnnual': 1000,
      'electricityPrice': 0.4,
      'ghiAnnual': 1200,
      'pr': 0.8,
    });
    expect(body, isNotNull);
    expect(body!['electricity_price'], 0.4);
    expect(body['ghi_annual'], 1200);
    expect(body.containsKey('degradation_rate'), isFalse);
  });

  testWidgets('solar and wind finance fields start empty', (t) async {
    for (final screen in const [SolarFinanceScreen(), WindFinanceScreen()]) {
      await t.pumpWidget(MaterialApp(home: screen));
      await t.pump();
      expect(t.takeException(), isNull);
      final fields = t.widgetList<TextField>(find.byType(TextField));
      expect(fields, isNotEmpty);
      for (final field in fields) {
        expect(field.controller?.text ?? '', isEmpty);
      }
    }
    expect(find.text('80'), findsNothing);
    expect(find.text('0.30'), findsNothing);
  });
}
