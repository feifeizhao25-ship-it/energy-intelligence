import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/models/project.dart';
import 'package:energy_app/services/project_cover.dart';

Project _p(String id, String type, DateTime created) => Project(
      id: id,
      userId: 'u',
      name: id,
      projectType: type,
      status: 'draft',
      lat: 0,
      lng: 0,
      address: '',
      province: '',
      capacityMw: 10,
      tags: const [],
      createdAt: created,
    );

void main() {
  setUp(resetProjectCoversForTest);

  test('same-type projects get distinct dedicated covers and a third is not reused', () async {
    final projects = [
      _p('b', 'solar_pv', DateTime(2026, 2, 1)),
      _p('a', 'solar_pv', DateTime(2026, 1, 1)),
      _p('c', 'solar_pv', DateTime(2026, 3, 1)),
    ];
    await assignProjectCovers(projects);
    expect(projectCoverAsset(projects[1]), 'assets/images/energy_project_solar_ground.jpg');
    expect(projectCoverAsset(projects[0]), 'assets/images/energy_project_solar_floating.jpg');
    expect(projectCoverAsset(projects[2]), isNull);
  });

  test('unknown types have no generic fallback cover', () async {
    final project = _p('x', 'other', DateTime(2026, 1, 1));
    await assignProjectCovers([project]);
    expect(projectCoverAsset(project), isNull);
  });
}
