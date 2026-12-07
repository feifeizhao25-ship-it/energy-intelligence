import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global/screens/resource/resource_fields.dart';

void main() {
  test('backend solar and wind payloads keep their values, and missing keys stay missing', () {
    const solar = {
      'lat': 30.27,
      'lng': 120.15,
      'ghi': 1290.7,
      'score': 33.8,
      'gb_grade': 'C',
    };
    expect(resourceNumber(solar, 'ghi'), '1290.7');
    expect(resourceNumber(solar, 'dni'), '—');
    expect(resourceGrade(solar), 'C');

    const wind = {
      'lat': 41.0,
      'lng': 113.0,
      'mean_speed': 6.04,
      'score': 31.9,
      'gb_grade': 2,
    };
    expect(resourceNumber(wind, 'mean_speed', digits: 2), '6.04');
    expect(resourceNumber(wind, 'wind_power_density'), '—');
    expect(resourceGrade(wind), '2');
    expect(resourceGrade({}), '—');
  });
}
