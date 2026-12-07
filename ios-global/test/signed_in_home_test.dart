import 'package:energy_global_ios/screens/auth/signed_in_home.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('the signed-in home replaces the login stack, so the root has no back arrow', (tester) async {
    await tester.pumpWidget(MaterialApp(
      routes: {
        '/main': (_) => const Scaffold(body: Text('HOME')),
      },
      home: Builder(
        builder: (context) => TextButton(
          onPressed: () => Navigator.of(context).push(MaterialPageRoute(
            builder: (routeContext) => TextButton(
              onPressed: () => openSignedInHome(routeContext),
              child: const Text('finish'),
            ),
          )),
          child: const Text('start'),
        ),
      ),
    ));
    await tester.tap(find.text('start'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('finish'));
    await tester.pumpAndSettle();
    expect(find.text('HOME'), findsOneWidget);
    expect(find.text('start'), findsNothing);
    final navigator = tester.state<NavigatorState>(find.byType(Navigator));
    expect(navigator.canPop(), isFalse);
  });
}
