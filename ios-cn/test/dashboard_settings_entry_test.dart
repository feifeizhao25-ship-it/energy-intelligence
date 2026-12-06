import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/dashboard/dashboard_screen.dart';

void main() {
  testWidgets('首页标题行的设置按钮进入设置页', (t) async {
    await t.pumpWidget(MaterialApp(
      routes: {
        '/settings': (_) => const Scaffold(body: Text('设置页')),
      },
      home: DashboardScreen(projectsLoader: () async => const []),
    ));
    await t.pump();
    expect(find.byKey(const Key('openSettings')), findsOneWidget);
    expect(find.byTooltip('设置'), findsOneWidget);
    await t.tap(find.byTooltip('设置'));
    await t.pumpAndSettle();
    expect(find.text('设置页'), findsOneWidget);
  });
}
