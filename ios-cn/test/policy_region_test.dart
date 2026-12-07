import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/policy/policy_region.dart';

void main() {
  test('按地区筛选，不编造没有地区的条目', () {
    final rows = [
      {'title': '全国', 'region': '全国'},
      {'title': '浙江', 'region': '浙江'},
      {'title': '无地区'},
    ];
    expect(policiesForRegion(rows, '浙江').single['title'], '浙江');
    expect(policiesForRegion(rows, '全部'), hasLength(3));
    expect(policyRegionOptions(rows), ['全国', '浙江']);
  });

  testWidgets('选中地区后只计对得上的条目', (t) async {
    await t.pumpWidget(MaterialApp(
      home: PolicyRegionScreen(loader: () async => [
        {'title': '全国', 'region': '全国'},
        {'title': '浙江', 'region': '浙江'},
      ]),
    ));
    await t.pumpAndSettle();
    expect(find.text('2 条'), findsOneWidget);
    await t.tap(find.byKey(const Key('policyRegion')));
    await t.pumpAndSettle();
    await t.tap(find.text('浙江').last);
    await t.pumpAndSettle();
    expect(find.text('1 条'), findsOneWidget);
  });

  testWidgets('没有条目时说明空状态', (t) async {
    await t.pumpWidget(const MaterialApp(home: PolicyRegionScreen()));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('policyRegionEmpty')), findsOneWidget);
  });
}
