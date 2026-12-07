import 'package:energy_global_ios/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('only an explicit model_called false may drop the label', () {
    expect(answerIsModelGenerated(null), isTrue);
    expect(answerIsModelGenerated({'model_called': true}), isTrue);
    expect(answerIsModelGenerated({'model_called': false}), isFalse);
  });

  testWidgets('a limitation sentence does not replace the model-generated label', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: AiAssistantScreen(chat: (message, style) async => {
        'message': 'Bottom line: IRR is about 8%.',
        'ai_metadata': {'model_called': true},
        'structured': {
          'headline': 'IRR is about 8%.',
          'limitations': ['Tariffs can change.'],
          'key_numbers': [],
          'basis': [],
          'risks': [],
          'glossary': [],
        },
      }),
    ));
    await tester.enterText(find.byKey(const Key('aiInput')), 'q');
    await tester.tap(find.byKey(const Key('aiSend')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('aigcLabel')), findsOneWidget);
    expect(find.text(modelGeneratedLabel), findsOneWidget);
  });

  testWidgets('a library excerpt is not labelled as model-generated', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: AiAssistantScreen(chat: (message, style) async => {
        'message': 'No model is configured. The text below is a retrieved excerpt.',
        'ai_metadata': {'model_called': false, 'stand_in': 'library_only'},
      }),
    ));
    await tester.enterText(find.byKey(const Key('aiInput')), 'q');
    await tester.tap(find.byKey(const Key('aiSend')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('aigcLabel')), findsNothing);
  });
}
