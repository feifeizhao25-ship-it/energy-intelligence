// 国内版光伏测算：界面按万元录入，接口按元和元/W 计算。
// 真机 2026-12-26：把万元当成元会得到内部收益率 174826.19%、度电成本 0、净现值被再标成百万。

const double kWanYuan = 10000.0;

double asDouble(dynamic value, [double fallback = 0]) {
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value) ?? fallback;
  return fallback;
}

/// 把测算页的万元口径换成 `/api/v1/finance/solar` 的字段。
Map<String, dynamic> solarLegacyToApi(Map<String, dynamic> legacy) {
  final capMw = asDouble(legacy['capacityMwp'] ?? legacy['capacityMw']);
  final capexWan = asDouble(legacy['capexTotal']);
  final opexWan = asDouble(legacy['opexAnnual']);
  final pr = asDouble(legacy['pr'], 0.78);
  final elecPrice = asDouble(legacy['electricityPrice'], 0.35);
  final ghi = asDouble(legacy['ghiAnnual'], 1456.0);
  final capexYuan = capexWan * kWanYuan;
  final opexYuan = opexWan * kWanYuan;
  final cpW = capexYuan > 0 && capMw > 0 ? capexYuan / (capMw * 1e6) : 4.85;
  final prValue = pr > 1 ? pr / 100.0 : pr;
  final cf = prValue.clamp(0.10, 0.35).toDouble();
  final opKw = capMw > 0 ? opexYuan / (capMw * 1000) : 28.75;
  return {
    'capacity_mw': capMw,
    'capex_per_w': cpW,
    'opex_per_kw_yr': opKw,
    'electricity_price': elecPrice,
    'electricity_price_unit': 'per_kwh',
    'ghi_annual': ghi,
    'capacity_factor': cf,
    'degradation_rate': 0.005,
    'project_life': 25,
    'currency': 'CNY',
    'itc_rate': 0,
  };
}

Map<String, dynamic> unwrapFinancePayload(Map<String, dynamic> resp) {
  final data = resp['data'];
  if (data is Map<String, dynamic>) return data;
  if (data is Map) return Map<String, dynamic>.from(data);
  return resp;
}

/// 把接口原文映射成结果页使用的字段。IRR 保持百分数，NPV 保持元，LCOE 保持元/kWh。
Map<String, dynamic> mapSolarFinanceResponse(
  Map<String, dynamic> resp, {
  required double capMw,
  required double capexWan,
  required double opexWan,
  required double elecPrice,
}) {
  final payload = unwrapFinancePayload(resp);
  final irr = payload['irr'] ?? payload['irr_equity'] ?? payload['irrEquity'];
  final npv = payload['npv'] ?? payload['equity_npv'];
  final lcoe = payload['lcoe'];
  final payback = payload['payback_years'] ?? payload['payback'] ?? payload['paybackStatic'];
  return {
    'id': '',
    'modelType': 'solar',
    'modelName': '光伏财务模型',
    'capacityMwp': payload['capacity_mw'] ?? capMw,
    'capexTotal': capexWan,
    'opexAnnual': opexWan,
    'electricityPrice': payload['electricity_price'] ?? elecPrice,
    'irrEquity': irr == null ? 0.0 : asDouble(irr),
    'npv': npv == null ? 0.0 : asDouble(npv),
    'lcoe': lcoe == null ? 0.0 : asDouble(lcoe),
    'paybackStatic': payback == null ? 0.0 : asDouble(payback),
    'annualCashflow': payload['cashflows'] ?? payload['annual_cashflows'] ?? payload['annualCashflow'] ?? [],
  };
}

String formatNpvWan(double npvYuan) {
  final wan = npvYuan / kWanYuan;
  return '¥${wan.toStringAsFixed(1)}万';
}

String formatIrrPct(double irrPct) => '${irrPct.toStringAsFixed(2)}%';

String formatLcoe(double lcoe) => '¥${lcoe.toStringAsFixed(4)}/kWh';

/// 电站测算结果的合理区间。越界通常是单位或字段映射错误，不能直接展示。
bool solarMetricsLookReasonable({
  required double irrPct,
  required double lcoe,
  required double npvYuan,
}) {
  if (irrPct.isNaN || lcoe.isNaN || npvYuan.isNaN) return false;
  if (irrPct < -50 || irrPct > 80) return false;
  if (lcoe < 0.05 || lcoe > 2.5) return false;
  return true;
}
