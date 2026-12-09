import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/screens/operations/cleaning_screen.dart';

void main() {
  testWidgets('cleaning inputs start empty and do not send a sample', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: CleaningScreen()));
    await tester.pump();

    expect(find.text('0.003'), findsNothing);
    expect(find.text('1200'), findsNothing);
    expect(find.text('18000'), findsNothing);
    expect(find.textContaining('0.3%'), findsNothing);

    final fields = tester.widgetList<TextField>(find.byType(TextField));
    expect(fields.length, 3);
    for (final field in fields) {
      expect(field.controller?.text, '');
    }

    await tester.tap(find.text('Calculate Optimal Interval'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(find.text('Enter the soiling rate, cleaning cost, and daily revenue.'), findsOneWidget);
  });
}
