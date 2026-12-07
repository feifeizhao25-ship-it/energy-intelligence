/// 国内光伏财务页的单位和字段，与 POST /api/v1/finance/solar 对齐。
///
/// 界面投资、运维是万元。容量系数由年利用小时数（辐照 × 性能系数）除以全年小时数，
/// 不能把性能系数乘 100 当成容量系数。人民币项目不传美国投资抵免。
/// 所得税率只在编译参数 FINANCE_CN_TAX_RATE 有值时发送，空着交给服务端标成待拍板。
const String financeCnTaxRate = String.fromEnvironment('FINANCE_CN_TAX_RATE');

double _num(Object? value, double fallback) => value is num ? value.toDouble() : fallback;

Map<String, dynamic> domesticSolarFinanceBody(Map<String, dynamic> legacy) {
  final capacityMw = _num(legacy['capacityMwp'] ?? legacy['capacityMw'], 0);
  final capexWan = _num(legacy['capexTotal'], 0);
  final opexWan = _num(legacy['opexAnnual'], 0);
  final pr = _num(legacy['pr'], 0.78);
  final ghi = _num(legacy['ghiAnnual'], 0);
  final price = _num(legacy['electricityPrice'], 0);
  final watts = capacityMw * 1000000;
  final kilowatts = capacityMw * 1000;
  final body = <String, dynamic>{
    'capacity_mw': capacityMw,
    'capex_per_w': watts > 0 ? (capexWan * 10000) / watts : 0,
    'opex_per_kw_yr': kilowatts > 0 ? (opexWan * 10000) / kilowatts : 0,
    'electricity_price': price,
    'electricity_price_unit': 'per_kwh',
    'ghi_annual': ghi,
    'capacity_factor': ghi * pr / 8760,
    'degradation_rate': 0.005,
    'project_life': 25,
    'currency': 'CNY',
    'itc_rate': 0,
  };
  final tax = double.tryParse(financeCnTaxRate);
  if (tax != null) body['tax_rate'] = tax;
  return body;
}

/// 422 或换算结果越界时，页面上要留下这句话，不能只靠一闪而过的提示。
String solarFinanceFailure(Object error, {double? capacityFactor}) {
  if (capacityFactor != null && (capacityFactor < 0.10 || capacityFactor > 0.35)) {
    return '按辐照和性能系数算出的容量系数超出服务端接受范围，没有提交。请核对辐照和性能系数。';
  }
  final text = error.toString();
  if (text.contains('422') || text.contains('ApiException(422')) {
    return '计算没有通过校验。投资和运维已按万元换算，容量系数按年利用小时数计算。请核对输入后重试。';
  }
  return '计算失败，请稍后重试。';
}
