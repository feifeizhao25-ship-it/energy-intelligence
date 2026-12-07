import 'package:energy_app/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('空白和机器摘录保持待审核', () {
    expect(sourceReviewLabel(null), '待审核');
    expect(sourceReviewLabel('auto_extracted'), '待审核');
    expect(sourceReviewLabel('已核验'), '待审核');
    expect(sourceReviewLabel('已审核'), '已审核');
  });

  testWidgets('每条引用都带审核状态', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: AiAssistantScreen(chat: (message, style) async => {
        'message': '一句话结论：见 [S1]。',
        'structured': {
          'headline': '见已收录记录。',
          'basis': [
            {'ref': 'S1', 'title': '示例文件', 'review_label': '待审核'},
          ],
        },
      }),
    ));
    await tester.enterText(find.byKey(const Key('aiInput')), 'q');
    await tester.tap(find.byKey(const Key('aiSend')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('basisReview_0')), findsOneWidget);
    expect(find.text('待审核'), findsWidgets);
    expect(find.text('已核验'), findsNothing);
  });
}
