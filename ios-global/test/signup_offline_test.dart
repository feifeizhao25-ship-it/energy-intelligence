import 'package:energy_global_ios/screens/auth/register_screen.dart';
import 'package:energy_global_ios/services/api_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a server message is shown, and any other failure asks about the network', () {
    expect(signupFailureText(ApiException(400, 'Email is already registered.')), 'Email is already registered.');
    expect(signupFailureText(Exception('SocketException')), signupOfflineMessage);
  });

  testWidgets('Sign Up shows the network prompt when the request never reaches the server', (tester) async {
    await tester.binding.setSurfaceSize(const Size(800, 1400));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(MaterialApp(
      home: RegisterScreen(register: ({
        required String name,
        required String email,
        required String password,
        required String company,
        required String role,
        required bool dataTransferConsent,
      }) async {
        throw Exception('offline');
      }),
    ));
    await tester.enterText(find.byType(TextField).at(0), 'Ada Lovelace');
    await tester.enterText(find.byType(TextField).at(1), 'ada@example.com');
    await tester.enterText(find.byType(TextField).at(2), 'password1');
    await tester.tap(find.text('Continue'));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(Checkbox));
    await tester.pump();
    await tester.ensureVisible(find.text('Sign Up'));
    await tester.tap(find.text('Sign Up'));
    await tester.pump();
    expect(find.byKey(const Key('signupError')), findsOneWidget);
    expect(find.text(signupOfflineMessage), findsOneWidget);
  });
}
