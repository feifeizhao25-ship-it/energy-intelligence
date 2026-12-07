import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/widgets/keyboard_done.dart';

void main() {
  testWidgets('键盘弹起时出现完成', (t) async {
    await t.pumpWidget(const MediaQuery(
      data: MediaQueryData(viewInsets: EdgeInsets.only(bottom: 280)),
      child: MaterialApp(home: KeyboardDoneLayer(child: SizedBox.shrink())),
    ));
    expect(find.text('完成'), findsOneWidget);
    await t.tap(find.byKey(const Key('keyboardDone')));
    await t.pump();
    expect(t.takeException(), isNull);
  });
}
