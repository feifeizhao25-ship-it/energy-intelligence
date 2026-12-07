import 'package:energy_app/features/user_rest.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('没有权威标记的论文保持待审核', () {
    expect(paperIsAuthoritative({'title': 'x', 'url': 'https://example.test'}), isFalse);
    expect(paperIsAuthoritative({'authoritative': true, 'review_status': '待审核'}), isFalse);
    expect(paperPendingNotice(2), contains('待审核'));
    expect(paperPendingNotice(2), contains('不展开正文'));
  });

  test('项目对比只列出已保存字段，缺项写未填写', () {
    final lines = compareProjectMaps(
      {'name': '甲', 'capacityMw': 2},
      {'name': '乙'},
    );
    expect(lines.first.left, '甲');
    expect(lines.last.left, '2');
    expect(lines.last.right, '未填写');
    expect(lines.map((line) => line.label).join(), isNot(contains('收益率')));
  });

  test('演示路径不写装机和电价数字', () {
    final text = demoJourneys.values.expand((steps) => steps).join();
    expect(text, isNot(contains('MW')));
    expect(text, isNot(contains('元')));
    expect(roleReason('政府/园区'), contains('政策'));
  });
}
