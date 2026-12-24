import 'package:energy_app/main.dart';
import 'package:energy_app/screens/dashboard/dashboard_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('嵌入 MainNavigation 时首页不再绘制第二层底部导航栏', (tester) async {
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    tester.view.physicalSize = const Size(390, 844);

    await tester.pumpWidget(const MaterialApp(home: MainNavigation()));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.byType(BottomNavigationBar), findsNothing);
    expect(find.byKey(const Key('navTab0')), findsOneWidget);

    await tester.pumpWidget(const MaterialApp(home: DashboardScreen()));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.byType(BottomNavigationBar), findsOneWidget);
  });

  testWidgets('embedded DashboardScreen 不渲染底部导航栏', (tester) async {
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    tester.view.physicalSize = const Size(390, 844);
    await tester.pumpWidget(const MaterialApp(home: DashboardScreen(embedded: true)));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.byType(BottomNavigationBar), findsNothing);
  });
}
