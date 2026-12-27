import 'package:energy_app/models/financial_model.dart';
import 'package:energy_app/services/solar_finance_wire.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('测算页万元换成元/W，不再把 48500 当成 48500 元', () {
    final body = solarLegacyToApi({
      'capacityMwp': 100,
      'capexTotal': 48500,
      'opexAnnual': 287.5,
      'pr': 0.78,
      'electricityPrice': 0.35,
      'ghiAnnual': 1456.8,
    });
    expect(body['capex_per_w'], closeTo(4.85, 1e-9));
    expect(body['opex_per_kw_yr'], closeTo(28.75, 1e-9));
    expect(body['currency'], 'CNY');
    expect(body['electricity_price_unit'], 'per_kwh');
    expect(body['itc_rate'], 0);
  });

  test('错误单位会得到真机上的异常结果，正确映射后落在合理区间', () {
    expect(
      solarMetricsLookReasonable(irrPct: 174826.19, lcoe: 0.0, npvYuan: 868842530.3),
      isFalse,
    );
    expect(
      solarMetricsLookReasonable(irrPct: 17.20, lcoe: 0.1641, npvYuan: 407126843.17),
      isTrue,
    );
  });

  test('结果页按百分数、万元和元/kWh 展示，并识别后端蛇形字段', () {
    final mapped = mapSolarFinanceResponse(
      {'irr': 17.1983, 'npv': 407126843.17, 'lcoe': 0.1641, 'payback_years': 3.0, 'cashflows': [1, 2]},
      capMw: 100,
      capexWan: 48500,
      opexWan: 287.5,
      elecPrice: 0.35,
    );
    final model = FinancialModel.fromJson(mapped);
    expect(formatIrrPct(model.irrEquity), '17.20%');
    expect(formatNpvWan(model.npv), '¥40712.7万');
    expect(formatLcoe(model.lcoe), '¥0.1641/kWh');
    final snake = FinancialModel.fromJson({'irr': 52.71, 'lcoe': 0.1863, 'npv': 10000});
    expect(snake.irrEquity, 52.71);
    expect(snake.lcoe, 0.1863);
  });
}
