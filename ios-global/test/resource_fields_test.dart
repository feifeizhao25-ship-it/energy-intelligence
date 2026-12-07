import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/screens/resource/resource_fields.dart';

void main() {
  test('backend solar and wind payloads keep their values, and missing keys stay missing', () {
    const solar = {
      'ghi': 1290.7,
      'score': 33.8,
      'gb_grade': 'C',
    };
    expect(resourceNumber(solar, 'ghi'), '1290.7');
    expect(resourceNumber(solar, 'dni'), '—');
    expect(resourceGrade(solar), 'C');
    expect(resourceNumber(const {'mean_speed': 6.04}, 'mean_speed', digits: 2), '6.04');
    expect(resourceGrade(const {'gb_grade': 2, 'resource_class': 'IV'}), '2');
    expect(resourceGrade({}), '—');
  });
}
