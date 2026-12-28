import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

const dedicated = [
  'assets/images/energy_account_settings.jpg',
  'assets/images/energy_ai_assistant.jpg',
  'assets/images/energy_empty_dashboard_projects.jpg',
  'assets/images/energy_empty_health_project.jpg',
  'assets/images/energy_empty_health_report.jpg',
  'assets/images/energy_empty_library_review.jpg',
  'assets/images/energy_empty_library_search.jpg',
  'assets/images/energy_empty_policy_alerts.jpg',
  'assets/images/energy_empty_projects_list.jpg',
  'assets/images/energy_empty_projects_search.jpg',
  'assets/images/energy_empty_research.jpg',
  'assets/images/energy_empty_state.jpg',
  'assets/images/energy_finance_solar.jpg',
  'assets/images/energy_finance_storage.jpg',
  'assets/images/energy_finance_wind.jpg',
  'assets/images/energy_hero_banner.jpg',
  'assets/images/energy_library_archive.jpg',
  'assets/images/energy_library_cover.jpg',
  'assets/images/energy_map_card.jpg',
  'assets/images/energy_project_hybrid.jpg',
  'assets/images/energy_project_hybrid_microgrid.jpg',
  'assets/images/energy_project_solar_floating.jpg',
  'assets/images/energy_project_solar_ground.jpg',
  'assets/images/energy_project_storage_commercial.jpg',
  'assets/images/energy_project_storage_racks.jpg',
  'assets/images/energy_project_wind_offshore.jpg',
  'assets/images/energy_project_wind_ridge.jpg',
  'assets/images/energy_projects_overview.jpg',
  'assets/images/energy_role_home.jpg',
  'assets/images/energy_role_library.jpg',
  'assets/images/energy_role_map_insights.jpg',
  'assets/images/energy_site_assessment.jpg',
];

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('all 32 dedicated CN images are packaged and referenced', () async {
    expect(dedicated, hasLength(32));
    final pubspec = File('pubspec.yaml').readAsStringSync();
    final dart = Directory('lib').listSync(recursive: true).whereType<File>().where((f) => f.path.endsWith('.dart')).map((f) => f.readAsStringSync()).join('\n');
    for (final asset in dedicated) {
      expect(File(asset).existsSync(), isTrue, reason: asset);
      expect(pubspec.contains(asset) || pubspec.contains('assets/images/'), isTrue, reason: asset);
      expect(dart.contains(asset), isTrue, reason: 'Dart 页面未引用 $asset');
      final data = await rootBundle.load(asset);
      expect(data.lengthInBytes, greaterThan(1000), reason: asset);
    }
  });
}
