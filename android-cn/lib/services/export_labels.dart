/// 国内版「导出我的数据」弹窗字段名。接口键保持英文以便机读，界面只显示中文。
library;

const exportFieldLabels = <String, String>{
  'projects': '项目',
  'resource_assessments': '资源评估',
  'financial_models': '财务模型',
  'cashflow_projections': '现金流测算',
  'reports': '报告',
  'alert_rules': '预警规则',
  'payment_orders': '支付订单',
  'signup_source': '注册来源',
  'user': '账号资料',
  'consent': '授权偏好',
  'exported_at': '导出时间',
  'format_version': '格式版本',
};

/// 未知列表字段也不回传英文键名。
String exportFieldLabel(String key) => exportFieldLabels[key] ?? '其他记录';

/// 只统计列表字段，标签一律中文。
List<MapEntry<String, int>> exportRecordCounts(Map<String, dynamic> data) {
  return [
    for (final e in data.entries)
      if (e.value is List) MapEntry(exportFieldLabel(e.key), (e.value as List).length),
  ];
}
