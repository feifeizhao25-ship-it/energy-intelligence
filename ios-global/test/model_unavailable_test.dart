import 'package:energy_global_ios/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:energy_global_ios/services/api_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('a missing model is an error, not an answer', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: AiAssistantScreen(chat: (message, style) async {
        throw ApiException(503, 'The model is not available. No answer was generated.');
      }),
    ));
    await tester.enterText(find.byKey(const Key('aiInput')), 'What is the tariff?');
    await tester.tap(find.byKey(const Key('aiSend')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('answerCard')), findsNothing);
    expect(find.byKey(const Key('aiError')), findsOneWidget);
    expect(find.text('The model is not available. No answer was generated.'), findsOneWidget);
    expect(find.text('No data available'), findsNothing);
  });
}
