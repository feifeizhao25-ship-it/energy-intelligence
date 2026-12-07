import 'package:energy_global_ios/screens/library/reference_library_page.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a blank review status stays pending and is not marked reviewed', () {
    final entry = LibraryEntry.fromJson({
      'id': 'a',
      'title': 'Entry',
      'source': {'title': 'Original', 'publisher': 'Publisher', 'doc_no': '', 'url': '', 'url_note': '', 'read_scope': ''},
    });
    expect(entry.reviewStatus, 'Pending review');
    expect(entry.reviewStatus, isNot('Reviewed'));
  });
}
