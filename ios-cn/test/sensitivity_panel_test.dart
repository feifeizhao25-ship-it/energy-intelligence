import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/widgets/sensitivity_panel.dart';

void main() {
  testWidgets('敏感性分析展示电价造价和利用小时数情景', (t) async {
    await t.pumpWidget(const MaterialApp(
      home: Scaffold(
        body: SensitivityPanel(data: {
          'assumption': '各情景只改一项输入，结果来自财务测算接口。',
          'base': {'irr': 8.2, 'payback_years': 9.1},
          'scenarios': [
            {'factor': '基准', 'change': '0%', 'irr': 8.2, 'payback_years': 9.1},
            {'factor': '电价', 'change': '-10%', 'irr': 6.4, 'payback_years': 10.5},
            {'factor': '造价', 'change': '+10%', 'irr': 7.1, 'payback_years': 10.0},
            {'factor': '利用小时数', 'change': '-10%', 'irr': 6.8, 'payback_years': 10.2},
          ],
        }),
      ),
    ));
    expect(find.text('敏感性分析'), findsOneWidget);
    expect(find.text('电价'), findsWidgets);
    expect(find.text('造价'), findsWidgets);
    expect(find.text('利用小时数'), findsWidgets);
    expect(find.text('6.40%'), findsOneWidget);
  });
}
