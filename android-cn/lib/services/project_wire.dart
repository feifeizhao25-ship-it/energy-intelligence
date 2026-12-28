/// Translates between the server's project contract (technology, capacity_kw, location {latitude, longitude,
/// address}) and the flat shape the screens read (projectType, lat, lng, address, capacityMw). Without this a
/// project saved on the server shows as "solar, 0 MW, no place" in the list.
class ProjectWire {
  const ProjectWire._();

  static String projectTypeOf(Object? technology) {
    final t = (technology ?? '').toString().toLowerCase();
    if (t.contains('wind') || t.contains('风电') || t.contains('风力')) return 'wind';
    if (t.contains('storage') || t.contains('battery') || t.contains('储能')) return 'storage';
    if (t.contains('microgrid') || t.contains('微电网') || t.contains('hybrid') || t.contains('混合')) return 'hybrid';
    if (t.contains('charging') || t.contains('充电')) return 'charging';
    if (t.contains('hydrogen') || t.contains('氢能') || t.contains('绿氢')) return 'hydrogen';
    if (t.contains('solar') || t.contains('pv') || t.contains('crystalline') || t.contains('光伏') || t.contains('太阳能') || t.contains('floating') || t.contains('漂浮') || t.contains('水面')) {
      return 'solar_pv';
    }
    return t;
  }

  static double? _number(Object? v) {
    if (v is num) return v.toDouble();
    if (v is String) return double.tryParse(v);
    return null;
  }

  static Map<String, dynamic> fromWire(Map<String, dynamic> raw) {
    final loc = raw['location'];
    final locMap = loc is Map ? loc : const {};
    final address = (loc is String ? loc : locMap['address'])?.toString() ?? '';
    final lat = _number(locMap['latitude']) ?? _number(raw['latitude']) ?? _number(raw['lat']);
    final lng = _number(locMap['longitude']) ?? _number(raw['longitude']) ?? _number(raw['lng']);
    final kw = _number(raw['capacity_kw']);
    final mw = _number(raw['capacity_mw']) ?? _number(raw['capacityMw']) ?? (kw == null ? null : kw / 1000);
    final technology = raw['technology'] ?? raw['projectType'] ?? raw['type'] ?? raw['project_type'];
    final classifiedType = (raw['project_type'] ?? raw['projectType'] ?? projectTypeOf('$technology ${raw['name'] ?? ''} ${raw['subtype'] ?? ''}')).toString();
    return {
      ...raw,
      'technology': technology,
      'projectType': classifiedType.isEmpty ? projectTypeOf(technology) : projectTypeOf(classifiedType),
      'subtype': raw['subtype'],
      'cover_image': raw['cover_image'] ?? raw['coverImage'],
      'coverImage': raw['cover_image'] ?? raw['coverImage'],
      'location': address,
      'address': address,
      'lat': lat ?? 0.0,
      'lng': lng ?? 0.0,
      'latitude': lat,
      'longitude': lng,
      'capacity_mw': mw,
      'capacityMw': mw ?? 0.0,
      'created_at': raw['created_at'] ?? raw['createdAt'],
      'createdAt': raw['createdAt'] ?? raw['created_at'],
    };
  }

  /// Body for POST /api/v1/projects.
  static Map<String, dynamic> toWire({
    required String name,
    required String technology,
    required double capacityMw,
    required double latitude,
    required double longitude,
    String? address,
    String? description,
    String? countryCode,
  }) {
    return {
      'name': name,
      'technology': technology,
      'capacity_kw': capacityMw * 1000,
      'location': {
        'latitude': latitude,
        'longitude': longitude,
        if (address != null && address.trim().isNotEmpty) 'address': address.trim(),
        if (countryCode != null && countryCode.trim().isNotEmpty) 'country_code': countryCode.trim().toUpperCase(),
      },
      if (description != null && description.trim().isNotEmpty) 'description': description.trim(),
    };
  }

  /// POST responses are wrapped as {code, message, data}.
  static Map<String, dynamic> unwrap(Map<String, dynamic> resp) {
    final data = resp['data'];
    return data is Map ? Map<String, dynamic>.from(data) : resp;
  }
}
