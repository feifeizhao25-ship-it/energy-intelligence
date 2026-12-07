/// EnergyIQ solar finance uses the server model. Screen labels stay in the units
/// the person typed. Percent fields become fractions. Money stays USD.
Map<String, dynamic> globalSolarFinanceBody({
  required double capacityMw,
  required double capexUsdPerW,
  required double opexUsdPerKwYear,
  required double priceUsdPerMwh,
  required double itcPercent,
  required double debtPercent,
  required double interestPercent,
  required double taxPercent,
}) {
  return {
    'capacity_mw': capacityMw,
    'capex_per_w': capexUsdPerW,
    'opex_per_kw_yr': opexUsdPerKwYear,
    'electricity_price': priceUsdPerMwh,
    'electricity_price_unit': 'per_mwh',
    'currency': 'USD',
    'itc_rate': itcPercent / 100,
    'debt_ratio': debtPercent / 100,
    'interest_rate': interestPercent / 100,
    'tax_rate': taxPercent / 100,
    'project_life': 25,
  };
}

class SolarFinanceFigures {
  const SolarFinanceFigures({
    required this.irr,
    required this.npv,
    required this.lcoe,
    required this.payback,
    required this.cashflowMillions,
    required this.yearLabels,
  });

  final String irr;
  final String npv;
  final String lcoe;
  final String payback;
  final List<double> cashflowMillions;
  final List<String> yearLabels;
}

/// NPV from the engine is USD. LCOE is USD per kWh. A missing IRR or payback is N/A.
SolarFinanceFigures solarFinanceFigures(Map<String, dynamic> response) {
  final irr = response['irr'];
  final payback = response['payback_years'];
  final npv = response['npv'];
  final lcoe = response['lcoe'];
  final raw = response['cashflows'];
  final flows = <double>[];
  if (raw is List) {
    for (final item in raw) {
      if (item is num) flows.add(item.toDouble() / 1000000);
    }
  }
  return SolarFinanceFigures(
    irr: irr is num ? '${irr.toStringAsFixed(1)}%' : 'N/A',
    npv: npv is num ? _millionUsd(npv.toDouble()) : 'N/A',
    lcoe: lcoe is num ? '\$${lcoe.toStringAsFixed(3)}/kWh' : 'N/A',
    payback: payback is num ? '${payback.toStringAsFixed(1)} yr' : 'N/A',
    cashflowMillions: flows,
    yearLabels: [
      for (var year = 1; year <= flows.length; year++)
        (year == 1 || year == flows.length || year % 5 == 0) ? '$year' : '',
    ],
  );
}

String _millionUsd(double dollars) {
  final millions = dollars / 1000000;
  final sign = millions < 0 ? '-' : '';
  return '$sign\$${millions.abs().toStringAsFixed(1)} million';
}

/// Year numbers on a 25-bar chart. Empty slots are not drawn, so labels do not pile up.
List<String> cashflowYearLabels(int count) {
  return [
    for (var year = 1; year <= count; year++)
      (year == 1 || year == count || year % 5 == 0) ? '$year' : '',
  ];
}
