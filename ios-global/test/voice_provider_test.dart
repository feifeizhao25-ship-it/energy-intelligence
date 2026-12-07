import 'package:energy_global_ios/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('read-aloud says the voice provider is still pending', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: AiAssistantScreen(chat: (message, style) async => {
        'message': 'Bottom line: Check the assumption.',
        'structured': {'headline': 'Check the assumption.'},
      }),
    ));
    await tester.enterText(find.byKey(const Key('aiInput')), 'q');
    await tester.tap(find.byKey(const Key('aiSend')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('voiceProvider')), findsOneWidget);
    expect(find.textContaining('pending a decision'), findsOneWidget);
  });
}
