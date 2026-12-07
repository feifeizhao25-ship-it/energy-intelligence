import 'package:energy_app/models/diagnostic_report.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a missing health score stays empty instead of becoming 0', () {
    final missing = DiagnosticReport.fromJson({'health_score': null, 'note': '没有公式'});
    expect(missing.healthScore, isNull);
    expect(missing.healthGrade, isNull);
    expect(healthScoreFromJson(null), isNull);

    final camel = DiagnosticReport.fromJson({});
    expect(camel.healthScore, isNull);

    final zero = DiagnosticReport.fromJson({'healthScore': 0});
    expect(zero.healthScore, 0);
    expect(zero.healthGrade, 'F');
  });
}
