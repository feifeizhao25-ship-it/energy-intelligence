import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/models/financial_model.dart';

void main() {
  test('三套收益率分开，回收期可以是空', () {
    final model = FinancialModel.fromJson({
      'irrEquity': 8.0,
      'npv': 1.0,
      'lcoe': 0.3,
      'paybackStatic': null,
      'projectIrrPretax': 11.0,
      'projectIrrAftertax': 8.0,
      'equityIrr': 6.2,
      'annualCashflow': [1, 2],
    });
    expect(model.paybackStatic, isNull);
    expect(model.projectIrrPretax, 11);
    expect(model.projectIrrAftertax, isNot(model.equityIrr));
  });
}
