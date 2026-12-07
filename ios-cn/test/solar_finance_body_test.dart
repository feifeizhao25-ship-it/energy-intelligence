import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/services/solar_finance_body.dart';

void main() {
  test('默认输入换成后端能接受的容量系数，投资按万元而不是元', () {
    final body = domesticSolarFinanceBody({
      'capacityMwp': 100,
      'ghiAnnual': 1456.8,
      'pr': 0.78,
      'capexTotal': 48500,
      'opexAnnual': 287.5,
      'electricityPrice': 0.35,
    });
    expect(body['currency'], 'CNY');
    expect(body['itc_rate'], 0);
    expect(body.containsKey('tax_rate'), isFalse);
    expect(body['capex_per_w'], closeTo(4.85, 0.001));
    expect(body['opex_per_kw_yr'], closeTo(28.75, 0.001));
    expect(body['capacity_factor'], closeTo(1456.8 * 0.78 / 8760, 0.0001));
    expect(body['capacity_factor'], inInclusiveRange(0.10, 0.35));
    expect(body['electricity_price_unit'], 'per_kwh');
  });

  test('422 要在页面上说明原因', () {
    expect(solarFinanceFailure(Exception('ApiException(422): no')), contains('没有通过校验'));
    expect(solarFinanceFailure(Exception('x'), capacityFactor: 78), contains('没有提交'));
  });
}
