import 'dart:async';
import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/project.dart';

/// 同一类型最多两张专属示意图；超过后不再循环复用。
const Map<String, List<String>> kProjectCoverImages = {
  'solar_pv': [
    'assets/images/energy_project_solar_ground.jpg',
    'assets/images/energy_project_solar_floating.jpg',
  ],
  'wind': [
    'assets/images/energy_project_wind_offshore.jpg',
    'assets/images/energy_project_wind_ridge.jpg',
  ],
  'storage': [
    'assets/images/energy_project_storage_racks.jpg',
    'assets/images/energy_project_storage_commercial.jpg',
  ],
  'hybrid': [
    'assets/images/energy_project_hybrid.jpg',
    'assets/images/energy_project_hybrid_microgrid.jpg',
  ],
};

const _prefsKey = 'energy_project_cover_map_v1';

final Map<String, String> _coverMap = {};
bool _loaded = false;

String normalizeProjectType(String type) {
  switch (type) {
    case 'solar':
    case 'solar_pv':
    case 'pv':
      return 'solar_pv';
    case 'battery':
    case 'storage':
      return 'storage';
    default:
      return type;
  }
}

Future<void> _ensureLoaded() async {
  if (_loaded) return;
  _loaded = true;
  try {
    final prefs = await SharedPreferences.getInstance().timeout(const Duration(milliseconds: 300));
    final raw = prefs.getString(_prefsKey);
    if (raw == null || raw.isEmpty) return;
    final decoded = jsonDecode(raw);
    if (decoded is Map) {
      decoded.forEach((key, value) {
        if (key is String && value is String) _coverMap[key] = value;
      });
    }
  } catch (_) {
    // 测试环境或尚未接入插件时，继续使用内存映射。
  }
}

Future<void> _persist() async {
  try {
    final prefs = await SharedPreferences.getInstance().timeout(const Duration(milliseconds: 300));
    await prefs.setString(_prefsKey, jsonEncode(_coverMap));
  } catch (_) {}
}

/// 按创建时间和稳定项目 ID 排序，为同类型项目分配不重复的专属图，并持久保存。
Future<void> assignProjectCovers(List<Project> projects) async {
  await _ensureLoaded();
  final byType = <String, List<Project>>{};
  for (final project in projects) {
    final type = normalizeProjectType(project.projectType);
    if (!kProjectCoverImages.containsKey(type)) continue;
    byType.putIfAbsent(type, () => []).add(project);
  }

  for (final entry in byType.entries) {
    final images = kProjectCoverImages[entry.key]!;
    final sorted = [...entry.value]..sort((a, b) {
      final byTime = a.createdAt.compareTo(b.createdAt);
      return byTime != 0 ? byTime : a.id.compareTo(b.id);
    });
    final used = <String>{};
    for (final project in sorted) {
      final existing = _coverMap[project.id];
      if (existing != null && images.contains(existing)) {
        used.add(existing);
      }
    }
    for (final project in sorted) {
      final existing = _coverMap[project.id];
      if (existing != null && images.contains(existing)) continue;
      String? next;
      for (final image in images) {
        if (!used.contains(image)) {
          next = image;
          break;
        }
      }
      if (next == null) {
        _coverMap.remove(project.id);
      } else {
        _coverMap[project.id] = next;
        used.add(next);
      }
    }
  }
  await _persist();
}

/// 列表和详情共用同一映射。未知类型或同类型超过两张时返回空，不套用其他项目的图。
String? projectCoverAsset(Project project) {
  if (_coverMap.containsKey(project.id)) return _coverMap[project.id];
  if (_coverMap.isNotEmpty) return null;
  final images = kProjectCoverImages[normalizeProjectType(project.projectType)];
  if (images == null || images.isEmpty) return null;
  return images.first;
}

void resetProjectCoversForTest() {
  _coverMap.clear();
  _loaded = false;
}
