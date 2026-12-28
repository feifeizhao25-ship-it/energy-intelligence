import '../models/project.dart';

/// 每个细分类型对应一张专属封面；中英文枚举与项目名称关键词共用同一套规则。
const Map<String, String> kProjectCoverBySubtype = {
  'solar_ground': 'assets/images/energy_project_solar_ground.jpg',
  'solar_floating': 'assets/images/energy_project_solar_floating.jpg',
  'wind_offshore': 'assets/images/energy_project_wind_offshore.jpg',
  'wind_ridge': 'assets/images/energy_project_wind_ridge.jpg',
  'storage_racks': 'assets/images/energy_project_storage_racks.jpg',
  'storage_commercial': 'assets/images/energy_project_storage_commercial.jpg',
  'hybrid': 'assets/images/energy_project_hybrid.jpg',
  'hybrid_microgrid': 'assets/images/energy_project_hybrid_microgrid.jpg',
};

const List<(String, List<String>)> _subtypeRules = [
  ('hybrid_microgrid', ['hybrid_microgrid', 'microgrid', '微电网', '微网']),
  ('solar_floating', ['solar_floating', 'floating_pv', 'floating', '水面光伏', '漂浮光伏', '渔光']),
  ('solar_ground', ['solar_ground', 'ground_mount', '地面光伏', '集中式光伏', '农光', '山地光伏']),
  ('wind_offshore', ['wind_offshore', 'offshore_wind', 'offshore', '海上风电', '海上风']),
  ('wind_ridge', ['wind_ridge', 'onshore_wind', 'onshore', 'ridge', '山地风电', '陆上风电', '陆上风']),
  ('storage_commercial', ['storage_commercial', 'commercial_storage', '工商业储能', '用户侧储能', '商业储能']),
  ('storage_racks', ['storage_racks', 'utility_storage', '电站储能', '电网侧储能', '独立储能', '电池舱']),
  ('hybrid', ['hybrid', '风光互补', '风光储', '混合']),
];

const Map<String, String> _familyDefaultSubtype = {
  'solar_pv': 'solar_ground',
  'wind': 'wind_ridge',
  'storage': 'storage_racks',
  'hybrid': 'hybrid',
};

String normalizeProjectType(String type) {
  final value = type.trim().toLowerCase();
  if (value.contains('wind') || value.contains('风电') || value.contains('风力')) return 'wind';
  if (value.contains('storage') || value.contains('battery') || value.contains('储能')) return 'storage';
  if (value.contains('microgrid') || value.contains('微电网') || value.contains('hybrid') || value.contains('混合')) {
    return 'hybrid';
  }
  if (value.contains('charging') || value.contains('充电')) return 'charging';
  if (value.contains('hydrogen') || value.contains('氢能') || value.contains('绿氢')) return 'hydrogen';
  if (value.isEmpty ||
      value.contains('solar') ||
      value.contains('pv') ||
      value.contains('crystalline') ||
      value.contains('光伏') ||
      value.contains('太阳能')) {
    return value.isEmpty ? '' : 'solar_pv';
  }
  return type;
}

String? classifyProjectSubtype(Project project) {
  final text = [
    project.subtype,
    project.technology,
    project.projectType,
    project.name,
    ...project.tags,
  ].whereType<String>().join(' ').toLowerCase();
  if (text.trim().isEmpty) return null;
  for (final rule in _subtypeRules) {
    if (rule.$2.any((needle) => text.contains(needle.toLowerCase()))) {
      return rule.$1;
    }
  }
  return _familyDefaultSubtype[normalizeProjectType(project.projectType.isNotEmpty ? project.projectType : project.technology ?? '')];
}

/// 保留旧接口：列表现在按细分类型直接匹配封面，不再按创建顺序轮流套图。
Future<void> assignProjectCovers(List<Project> projects) async {
  for (final project in projects) {
    projectCoverAsset(project);
  }
}

String? projectCoverAsset(Project project) {
  final explicit = (project.coverImage ?? '').trim();
  if (explicit.isNotEmpty) {
    if (explicit.startsWith('assets/')) return explicit;
    if (explicit.startsWith('energy_project_')) return 'assets/images/$explicit';
  }
  final subtype = classifyProjectSubtype(project);
  if (subtype == null) return null;
  return kProjectCoverBySubtype[subtype];
}

void resetProjectCoversForTest() {}
