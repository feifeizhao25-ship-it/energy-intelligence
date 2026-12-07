import 'package:energy_app/screens/ai_assistant/answer_text.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('标题和加粗标记去掉，公式保留文字', () {
    final pieces = answerPieces('### 标题\n**加粗** 与 \$a + b\$');
    final text = pieces.map((piece) => piece.text).join();
    expect(text, isNot(contains('###')));
    expect(text, isNot(contains('**')));
    expect(text, contains('公式：a + b'));
    expect(pieces.any((piece) => piece.bold && piece.text == '加粗'), isTrue);
  });
}
