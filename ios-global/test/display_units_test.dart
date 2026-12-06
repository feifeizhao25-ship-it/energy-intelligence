import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/services/display_units.dart';

void main() {
  test('defaults stay metric', () {
    final units = DisplayUnits();
    expect(units.temperature(25), '25.0 °C');
    expect(units.irradiancePerYear(1800), '1800.0 kWh/m²/year');
    expect(units.powerDensity(400), '400.0 W/m²');
  });

  test('Fahrenheit and square feet convert the same reading', () {
    final units = DisplayUnits(fahrenheit: true, squareFeet: true);
    expect(units.temperature(0), '32.0 °F');
    expect(units.temperature(100), '212.0 °F');
    expect(units.irradiancePerYear(10.76391041671), '1.00 kWh/ft²/year');
    expect(units.powerDensity(10.76391041671), '1.00 W/ft²');
  });
}
