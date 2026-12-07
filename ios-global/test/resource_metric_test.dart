import 'package:energy_global_ios/screens/resource/resource_metric.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a missing resource reading is N/A, not zero', () {
    expect(resourceMetric(null), 'N/A');
    expect(resourceMetric(null, suffix: ' kWh/m²/year'), 'N/A');
    expect(turbulencePercent(null), 'N/A');
    expect(resourceMetric(1456, digits: 1), '1456.0');
    expect(turbulencePercent(0.12), '12.0%');
  });
}
