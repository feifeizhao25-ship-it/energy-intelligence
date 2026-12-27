class FinancialModel {
  final String id;
  final String modelType;
  final String modelName;
  final double capacityMwp;
  final double capexTotal;
  final double opexAnnual;
  final double electricityPrice;
  final double irrEquity;
  final double npv;
  final double lcoe;
  final double paybackStatic;
  final List<double> annualCashflow;

  FinancialModel({
    required this.id,
    required this.modelType,
    required this.modelName,
    required this.capacityMwp,
    required this.capexTotal,
    required this.opexAnnual,
    required this.electricityPrice,
    required this.irrEquity,
    required this.npv,
    required this.lcoe,
    required this.paybackStatic,
    required this.annualCashflow,
  });

  static double _num(dynamic value) {
    if (value is num) return value.toDouble();
    if (value is String) return double.tryParse(value) ?? 0.0;
    return 0.0;
  }

  factory FinancialModel.fromJson(Map<String, dynamic> json) {
    return FinancialModel(
      id: json['id'] ?? '',
      modelType: json['modelType'] ?? 'solar',
      modelName: json['modelName'] ?? '',
      capacityMwp: (json['capacityMwp'] ?? 0.0).toDouble(),
      capexTotal: (json['capexTotal'] ?? 0.0).toDouble(),
      opexAnnual: (json['opexAnnual'] ?? 0.0).toDouble(),
      electricityPrice: (json['electricityPrice'] ?? 0.0).toDouble(),
      irrEquity: _num(json['irrEquity'] ?? json['irr'] ?? json['irr_equity']),
      npv: _num(json['npv'] ?? json['equity_npv']),
      lcoe: _num(json['lcoe']),
      paybackStatic: _num(json['paybackStatic'] ?? json['payback_years'] ?? json['payback']),
      annualCashflow: List<double>.from(
        (json['annualCashflow'] ?? []).map((v) => (v as num).toDouble()),
      ),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'modelType': modelType,
      'modelName': modelName,
      'capacityMwp': capacityMwp,
      'capexTotal': capexTotal,
      'opexAnnual': opexAnnual,
      'electricityPrice': electricityPrice,
      'irrEquity': irrEquity,
      'npv': npv,
      'lcoe': lcoe,
      'paybackStatic': paybackStatic,
      'annualCashflow': annualCashflow,
    };
  }
}
