import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/screens/resource/wind_method.dart';

void main() {
  test('quotes the provider method and does not invent one', () {
    expect(
      windMethodNote({'wpd_method': 'P = 0.5 * rho * c^3 * Gamma(1+3/k), k=2'}),
      'P = 0.5 * rho * c^3 * Gamma(1+3/k), k=2',
    );
    expect(windMethodNote({}), 'No power-density method was returned.');
    expect(windMethodNote(null), 'No power-density method was returned.');
    expect(windMethodNote(null).contains('3%'), isFalse);
  });
}
