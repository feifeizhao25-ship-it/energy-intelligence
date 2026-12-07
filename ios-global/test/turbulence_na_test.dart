import 'package:energy_global_ios/screens/resource/wind_resource_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('missing turbulence is N/A and a real value stays a percent', () {
    expect(turbulenceLabel(null), 'N/A');
    expect(turbulenceLabel(''), 'N/A');
    expect(turbulenceLabel(0.11), '11.0%');
  });

  testWidgets('a wind result without turbulence does not show 0.0%', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: WindResourceScreen(assess: (lat, lng) async => {
        'mean_speed': 6.2,
        'score': 40,
        'weibull_k': 2,
        'wind_power_density': 180,
        'resource_class': 'III',
      }),
    ));
    await tester.enterText(find.byType(TextField).at(0), '31');
    await tester.enterText(find.byType(TextField).at(1), '-100');
    await tester.tap(find.text('Assess site'));
    await tester.pumpAndSettle();
    expect(find.text('N/A'), findsOneWidget);
    expect(find.text('0.0%'), findsNothing);
  });
}
