import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/widgets/calm_error_card.dart';

void main() {
  testWidgets('渲染失败时仍有导航栏和返回按钮', (t) async {
    await t.pumpWidget(const MaterialApp(home: CalmErrorCard()));
    expect(find.byKey(const Key('calm-error-back')), findsOneWidget);
    expect(find.byTooltip('返回'), findsOneWidget);
    expect(find.byType(AppBar), findsOneWidget);
    await t.tap(find.byKey(const Key('calm-error-back')));
    await t.pump();
    expect(t.takeException(), isNull);
  });
}
