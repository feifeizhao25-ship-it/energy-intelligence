import 'package:energy_app/models/resource_assessment.dart';
import 'package:energy_app/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:energy_app/screens/library/reference_library_page.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('展示层拦住投资建议，免责声明原文放行', () {
    expect(presentAnswer('这个项目值得投资'), bottomLineNotice);
    expect(presentAnswer('结果不构成投资建议'), contains('不构成投资建议'));
    expect(presentAnswer('**风速** 为 6 m/s'), '风速 为 6 m/s');
  });

  test('资料卡片补上生效、失效和记录中的复核日', () {
    final entry = LibraryEntry(
      id: 'a',
      title: 't',
      summary: '',
      points: const [],
      plainTip: '',
      caution: '',
      category: '',
      tags: const [],
      source: LibrarySource(title: 'f', publisher: 'p', docNo: '', url: '', urlNote: '', readScope: ''),
      status: '',
      statusNote: '',
      publishDate: '2024-01-01',
      effectiveDate: '2024-02-01',
      retrievedAt: '2024-03-01',
      reviewedAt: '2024-04-01',
      expiryDate: '2025-01-01',
      reviewStatus: '待审核',
    );
    final line = libraryTimeLine(entry);
    expect(line, contains('生效 2024-02-01'));
    expect(line, contains('失效 2025-01-01'));
    expect(line, contains('不是人工审核'));
    expect(line, isNot(contains('已核验')));
  });

  test('资源结果读后端的排放因子说明和通用容量因子', () {
    final row = ResourceAssessment.fromJson({
      'mean_speed': 6.5,
      'emission_factor_note': '按2023年北京省级因子核算',
      'capacity_factor_generic': 0.31,
      'power_curve_note': '不是厂商机型',
    });
    expect(row.emissionFactorNote, contains('北京'));
    expect(row.capacityFactorGeneric, 0.31);
    expect(row.powerCurveNote, '不是厂商机型');
  });
}
