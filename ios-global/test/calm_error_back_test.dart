import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/widgets/calm_error_card.dart';

void main() {
  testWidgets('a failed screen keeps a back button', (t) async {
    await t.pumpWidget(const MaterialApp(home: CalmErrorCard()));
    expect(find.byKey(const Key('calm-error-back')), findsOneWidget);
    expect(find.byType(AppBar), findsOneWidget);
  });
}
