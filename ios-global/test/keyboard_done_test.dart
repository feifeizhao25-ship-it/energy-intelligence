import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/widgets/keyboard_done.dart';

void main() {
  testWidgets('the done bar appears above the keyboard', (t) async {
    await t.pumpWidget(const MediaQuery(
      data: MediaQueryData(viewInsets: EdgeInsets.only(bottom: 280)),
      child: MaterialApp(home: KeyboardDoneLayer(english: true, child: SizedBox.shrink())),
    ));
    expect(find.text('Done'), findsOneWidget);
  });
}
