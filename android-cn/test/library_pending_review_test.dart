import 'package:energy_app/screens/library/reference_library_page.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('空白审核状态按待审核处理，不写成已审核', () {
    final entry = LibraryEntry.fromJson({
      'id': 'a',
      'title': '文件',
      'source': {'title': '原文', 'publisher': '机构', 'doc_no': '', 'url': '', 'url_note': '', 'read_scope': ''},
    });
    expect(entry.reviewStatus, '待审核');
    expect(entry.reviewStatus, isNot('已审核'));
  });
}
