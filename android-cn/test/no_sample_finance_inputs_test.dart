import 'package:energy_app/screens/calculator_screen.dart';
import 'package:energy_app/screens/finance/solar_finance_screen.dart';
import 'package:energy_app/screens/finance/wind_finance_screen.dart';
import 'package:energy_app/services/api_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('缺电价或辐照时不补样例数字', () {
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
    expect(body.containsKey('project_life'), isFalse);
  });

  testWidgets('光伏、风电和收益计算器的输入框一开始是空的', (t) async {
    for (final screen in const [
      SolarFinanceScreen(),
      WindFinanceScreen(),
      CalculatorScreen(),
    ]) {
      await t.pumpWidget(MaterialApp(home: screen));
      await t.pump();
      expect(t.takeException(), isNull);
      final fields = t.widgetList<TextField>(find.byType(TextField));
      expect(fields, isNotEmpty);
      for (final field in fields) {
        expect(field.controller?.text ?? '', isEmpty);
      }
    }
    expect(find.text('0.35'), findsNothing);
    expect(find.text('1456.8'), findsNothing);
  });
}
