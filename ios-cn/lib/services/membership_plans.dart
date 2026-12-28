/// 主人锁定的会员价目，与网页 `web-frontend/src/lib/membership/plans.ts` 及
/// GET /api/v1/billing/plans 保持一致。接口失败时会员页仍展示这套价目，避免空白价格。
class MembershipPlan {
  final String id;
  final String name;
  final int monthlyPriceCny;
  final int yearlyPriceCny;
  final List<String> features;

  const MembershipPlan({
    required this.id,
    required this.name,
    required this.monthlyPriceCny,
    required this.yearlyPriceCny,
    required this.features,
  });

  bool get monthlyAvailable => monthlyPriceCny > 0;
}

const List<MembershipPlan> kLockedMembershipPlans = [
  MembershipPlan(id: 'free', name: '免费版', monthlyPriceCny: 0, yearlyPriceCny: 0, features: ['基础体验，建立认知', '每日少量 AI 对话与测算']),
  MembershipPlan(id: 'pro', name: '专业版', monthlyPriceCny: 198, yearlyPriceCny: 1980, features: ['资源查询、收益计算与文献检索', '适合个人从业者与分析师']),
  MembershipPlan(id: 'maintenance', name: '运维版', monthlyPriceCny: 298, yearlyPriceCny: 2980, features: ['专业运维诊断与检修管理', '电站健康与清洗决策']),
  MembershipPlan(id: 'full', name: '全能版', monthlyPriceCny: 398, yearlyPriceCny: 3980, features: ['测算、运维、文献与报告能力一并开通', '适合完整项目评估']),
  MembershipPlan(id: 'team', name: '团队版', monthlyPriceCny: 0, yearlyPriceCny: 9800, features: ['多账号协作', '共享项目与团队额度']),
  MembershipPlan(id: 'enterprise', name: '企业版', monthlyPriceCny: 0, yearlyPriceCny: 38000, features: ['企业级账号与接口能力', '按合同约定的定制支持']),
];

String formatCny(int amount) {
  final digits = amount.toString();
  final buf = StringBuffer();
  for (var i = 0; i < digits.length; i++) {
    final remain = digits.length - i;
    buf.write(digits[i]);
    if (remain > 1 && remain % 3 == 1) buf.write(',');
  }
  return '¥${buf.toString()}';
}

List<MembershipPlan> parseMembershipPlans(Object? raw) {
  final list = raw is List ? raw : const [];
  final parsed = <MembershipPlan>[];
  for (final item in list) {
    if (item is! Map) continue;
    final map = Map<String, dynamic>.from(item);
    final id = '${map['id'] ?? ''}';
    if (id.isEmpty) continue;
    parsed.add(MembershipPlan(
      id: id,
      name: '${map['name'] ?? ''}',
      monthlyPriceCny: (map['monthly_price_cny'] as num?)?.toInt() ?? 0,
      yearlyPriceCny: (map['yearly_price_cny'] as num?)?.toInt() ?? ((map['price_cents'] as num?)?.toInt() ?? 0) ~/ 100,
      features: [for (final f in (map['features'] as List? ?? const [])) '$f'],
    ));
  }
  return parsed;
}

List<MembershipPlan> mergeLockedPlans(List<MembershipPlan> remote) {
  if (remote.isEmpty) return kLockedMembershipPlans;
  final byId = {for (final plan in remote) plan.id: plan};
  return [
    for (final locked in kLockedMembershipPlans)
      MembershipPlan(
        id: locked.id,
        name: (byId[locked.id]?.name.isNotEmpty ?? false) ? byId[locked.id]!.name : locked.name,
        monthlyPriceCny: byId[locked.id]?.monthlyPriceCny ?? locked.monthlyPriceCny,
        yearlyPriceCny: byId[locked.id]?.yearlyPriceCny ?? locked.yearlyPriceCny,
        features: (byId[locked.id]?.features.isNotEmpty ?? false) ? byId[locked.id]!.features : locked.features,
      ),
  ];
}
