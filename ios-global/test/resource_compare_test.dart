import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/screens/resource/resource_compare.dart';

void main() {
  test('missing provider fields are not shown as zero or null', () {
    expect(resourceMetric(null, 'W/m²'), 'Not available');
    expect(resourceMetric('null', 'kWh/m²/yr'), 'Not available');
    expect(resourceClassLabel(null), 'Class not returned');
    expect(resourceMetric(186, 'W/m²'), '186 W/m²');
    expect(resourceCompareNote.contains('3%'), isFalse);
    expect(resourceCompareNote.contains('<'), isFalse);
  });

  test('sites without a score are not ranked first', () {
    final rows = [
      {'name': 'Missing', 'solarScore': null},
      {'name': 'Measured', 'solarScore': 2},
    ];
    rows.sort(compareResourceSites);
    expect(rows.first['name'], 'Measured');
  });

  test('the compare screen uses the note and does not print a raw null', () {
    final source = File('lib/screens/resource/compare_screen.dart').readAsStringSync();
    expect(source.contains('resourceCompareNote'), isTrue);
    expect(source.contains('resourceMetric'), isTrue);
    expect(source.contains(r"'${r['wpd']} W/m²'"), isFalse);
  });
}
