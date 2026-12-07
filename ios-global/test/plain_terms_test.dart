import 'package:energy_global_ios/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('the plain explanation is on the card before the bare term is the only text', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: AiAssistantScreen(chat: (message, style) async => {
        'message': 'Bottom line: Compare projects with LCOE.',
        'structured': {
          'headline': 'Compare projects with levelised cost.',
          'plain_terms': [
            {'term': 'LCOE', 'plain': 'Levelised cost of energy: lifetime cost spread over each unit of energy.'},
          ],
          'glossary': [],
        },
      }),
    ));
    await tester.enterText(find.byKey(const Key('aiInput')), 'q');
    await tester.tap(find.byKey(const Key('aiSend')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('plainTerm_LCOE')), findsOneWidget);
    expect(find.textContaining('Levelised cost of energy'), findsOneWidget);
    expect(
      tester.getTopLeft(find.byKey(const Key('answerHeadline'))).dy,
      lessThan(tester.getTopLeft(find.byKey(const Key('plainTerm_LCOE'))).dy),
    );
  });
}
