import 'package:energy_global_ios/screens/finance/global_solar_finance.dart';
import 'package:energy_global_ios/screens/finance/solar_finance_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('screen units become the engine body', () {
    final body = globalSolarFinanceBody(
      capacityMw: 100,
      capexUsdPerW: 1.2,
      opexUsdPerKwYear: 15,
      priceUsdPerMwh: 80,
      itcPercent: 30,
      debtPercent: 60,
      interestPercent: 5,
      taxPercent: 25,
    );
    expect(body['capex_per_w'], 1.2);
    expect(body['opex_per_kw_yr'], 15);
    expect(body['electricity_price'], 80);
    expect(body['electricity_price_unit'], 'per_mwh');
    expect(body['currency'], 'USD');
    expect(body['itc_rate'], 0.30);
    expect(body['debt_ratio'], 0.60);
    expect(body['interest_rate'], 0.05);
    expect(body['tax_rate'], 0.25);
  });

  test('a missing IRR is N/A and cash is shown in million USD', () {
    final figures = solarFinanceFigures({
      'irr': null,
      'npv': 2500000,
      'lcoe': 0.048,
      'payback_years': null,
      'cashflows': [1000000, 2000000],
    });
    expect(figures.irr, 'N/A');
    expect(figures.payback, 'N/A');
    expect(figures.npv, r'$2.5 million');
    expect(figures.lcoe, r'$0.048/kWh');
    expect(figures.cashflowMillions, [1, 2]);
  });

  test('year labels stay sparse so a 25-year chart does not overlap', () {
    final labels = cashflowYearLabels(25);
    expect(labels.where((label) => label.isNotEmpty).toList(), ['1', '5', '10', '15', '20', '25']);
  });

  testWidgets('calculate sends the body and shows N/A when IRR does not converge', (tester) async {
    Map<String, dynamic>? sent;
    await tester.binding.setSurfaceSize(const Size(900, 1600));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(MaterialApp(
      home: SolarFinanceScreen(
        initialStep: 3,
        calculate: (body) async {
          sent = body;
          return {'irr': null, 'npv': -1000000, 'lcoe': 0.12, 'payback_years': null, 'cashflows': List<double>.filled(25, 1000000)};
        },
      ),
    ));
    final calculate = find.byKey(const Key('solarFinanceCalculate'));
    await tester.ensureVisible(calculate);
    await tester.tap(calculate);
    await tester.pumpAndSettle();
    expect(sent?['capex_per_w'], 1.2);
    expect(sent?['electricity_price_unit'], 'per_mwh');
    expect(find.text('N/A'), findsNWidgets(2));
    expect(find.text(r'-$1.0 million'), findsOneWidget);
    expect(find.text('Equity cash flow (million USD)'), findsWidgets);
  });
}
