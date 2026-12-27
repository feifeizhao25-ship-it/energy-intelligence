import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/auth/login_screen.dart';
import 'package:energy_app/services/api_service.dart';
import 'package:energy_app/services/user_facing_error.dart';
import 'package:energy_app/theme/app_theme.dart';

Widget _host({LoginScreen? screen}) => MaterialApp(
      theme: AppTheme.buildTheme(),
      routes: {'/dashboard': (_) => const Scaffold(body: Text('DASHBOARD'))},
      home: screen ?? const LoginScreen(),
    );

void main() {
  testWidgets('empty email login shows Chinese required hint and does not call API', (t) async {
    var called = 0;
    await t.pumpWidget(_host(
      screen: LoginScreen(login: ({required email, required password}) async {
        called++;
        return 'token';
      }),
    ));
    await t.tap(find.widgetWithText(ElevatedButton, '登录'));
    await t.pump();
    expect(called, 0);
    expect(find.text(loginMissingCredentialsHint), findsOneWidget);
    expect(find.textContaining('ApiException'), findsNothing);
    expect(find.textContaining('422'), findsNothing);
  });

  testWidgets('server 422 is shown as Chinese hint, never ApiException(422)', (t) async {
    await t.pumpWidget(_host(
      screen: LoginScreen(login: ({required email, required password}) async {
        throw ApiException(422, '{"detail":[{"loc":["body","email"],"msg":"Field required"}]}');
      }),
    ));
    await t.enterText(find.byType(TextField).at(0), 'user@example.com');
    await t.enterText(find.byType(TextField).at(1), 'secret');
    await t.tap(find.widgetWithText(ElevatedButton, '登录'));
    await t.pump();
    expect(find.text(loginMissingCredentialsHint), findsOneWidget);
    expect(find.textContaining('ApiException'), findsNothing);
    expect(find.textContaining('422'), findsNothing);
  });
}
