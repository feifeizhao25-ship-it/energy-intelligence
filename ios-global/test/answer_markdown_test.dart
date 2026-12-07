import 'package:energy_global_ios/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:energy_global_ios/screens/ai_assistant/answer_text.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('headings and bold markers are removed and formulas stay in words', () {
    final pieces = answerPieces('### Title\n**bold** and \$a + b\$');
    final text = pieces.map((piece) => piece.text).join();
    expect(text, isNot(contains('###')));
    expect(text, isNot(contains('**')));
    expect(text, contains('Formula: a + b'));
    expect(pieces.any((piece) => piece.bold && piece.text == 'bold'), isTrue);
  });

  testWidgets('an unstructured reply shows the words, not the markers', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: AiAssistantScreen(chat: (message, style) async => {
        'message': '### 1. Title\n**bold** text',
      }),
    ));
    await tester.enterText(find.byKey(const Key('aiInput')), 'q');
    await tester.tap(find.byKey(const Key('aiSend')));
    await tester.pumpAndSettle();
    expect(find.textContaining('###'), findsNothing);
    expect(find.textContaining('**'), findsNothing);
    expect(find.textContaining('bold text'), findsOneWidget);
  });
}
