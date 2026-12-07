import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/screens/policy/policy_region.dart';

void main() {
  test('region filter keeps only the selected jurisdiction', () {
    final rows = [
      {'title': 'Federal', 'jurisdiction': 'Federal'},
      {'title': 'Texas', 'region': 'Texas'},
    ];
    expect(policiesForRegion(rows, 'Texas').single['title'], 'Texas');
    expect(policiesForRegion(rows, 'All'), hasLength(2));
  });
}
