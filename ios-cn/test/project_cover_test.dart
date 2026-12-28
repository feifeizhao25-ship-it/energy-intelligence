import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/models/project.dart';
import 'package:energy_app/services/project_cover.dart';
import 'package:energy_app/services/project_wire.dart';

Project _p(String id, String type, DateTime created, {String name = '', String? subtype, String? technology, String? cover}) => Project(
      id: id,
      userId: 'u',
      name: name.isEmpty ? id : name,
      projectType: type,
      status: 'draft',
      lat: 0,
      lng: 0,
      address: '',
      province: '',
      capacityMw: 10,
      tags: const [],
      createdAt: created,
      subtype: subtype,
      technology: technology ?? type,
      coverImage: cover,
    );

void main() {
  test('eight subtypes map to dedicated covers for Chinese and English enums', () {
    final cases = <(String, String, String)>[
      ('地面光伏一期', 'solar_pv', 'assets/images/energy_project_solar_ground.jpg'),
      ('盐城水面光伏', 'floating solar', 'assets/images/energy_project_solar_floating.jpg'),
      ('如东海上风电', 'Offshore Wind', 'assets/images/energy_project_wind_offshore.jpg'),
      ('张北山地风电', 'wind', 'assets/images/energy_project_wind_ridge.jpg'),
      ('独立储能电站', 'storage', 'assets/images/energy_project_storage_racks.jpg'),
      ('园区工商业储能', '工商业储能', 'assets/images/energy_project_storage_commercial.jpg'),
      ('风光互补示范', 'hybrid', 'assets/images/energy_project_hybrid.jpg'),
      ('海岛微电网', '微电网', 'assets/images/energy_project_hybrid_microgrid.jpg'),
    ];
    for (final item in cases) {
      final project = _p(item.$1, ProjectWire.projectTypeOf(item.$2), DateTime(2026, 1, 1), name: item.$1, technology: item.$2);
      expect(projectCoverAsset(project), item.$3, reason: item.$1);
    }
  });

  test('backend cover_image is honoured and unknown types have no generic fallback', () {
    final covered = _p('x', 'solar_pv', DateTime(2026, 1, 1), cover: 'energy_project_solar_floating.jpg');
    expect(projectCoverAsset(covered), 'assets/images/energy_project_solar_floating.jpg');
    final unknown = _p('y', 'other', DateTime(2026, 1, 1), technology: 'other');
    expect(projectCoverAsset(unknown), isNull);
    expect(projectCoverAsset(_p('z', 'charging', DateTime(2026, 1, 1), name: '高速充电桩', technology: '充电桩')), isNull);
  });
}
