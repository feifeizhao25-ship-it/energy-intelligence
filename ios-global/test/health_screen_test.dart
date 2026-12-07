import 'package:energy_global_ios/screens/operations/health_screen.dart';
import 'package:energy_global_ios/theme/app_theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('plant health does not invent a score or a fault', (tester) async {
    await tester.pumpWidget(MaterialApp(theme: AppTheme.buildTheme(), home: const HealthScreen()));
    expect(find.byKey(const Key('healthEmpty')), findsOneWidget);
    expect(find.text(healthNotConnected), findsOneWidget);
    final text = tester.widgetList<Text>(find.byType(Text)).map((w) => w.data ?? '').join('\n');
    expect(text.contains('84'), isFalse);
    expect(text.contains('%'), isFalse);
    expect(text.toLowerCase().contains('delhi'), isFalse);
    expect(text.toLowerCase().contains('inverter'), isFalse);
  });
}
