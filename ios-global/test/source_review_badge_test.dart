import 'package:energy_global_ios/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('blank and machine extracts stay pending', () {
    expect(sourceReviewLabel(null), 'Pending review');
    expect(sourceReviewLabel('auto_extracted'), 'Pending review');
    expect(sourceReviewLabel('not-reviewed'), 'Pending review');
    expect(sourceReviewLabel('Reviewed'), 'Reviewed');
  });

  testWidgets('each cited source shows a review badge', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: AiAssistantScreen(chat: (message, style) async => {
        'message': 'Bottom line: See [S1].',
        'structured': {
          'headline': 'See the cited record.',
          'basis': [
            {'ref': 'S1', 'title': 'NREL ATB', 'review_label': 'Pending review'},
          ],
        },
      }),
    ));
    await tester.enterText(find.byKey(const Key('aiInput')), 'q');
    await tester.tap(find.byKey(const Key('aiSend')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('basisReview_0')), findsOneWidget);
    expect(find.text('Pending review'), findsWidgets);
    expect(find.text('Verified'), findsNothing);
  });
}
