import 'package:energy_global_ios/features/user_rest.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('papers without an authoritative flag stay under review', () {
    expect(paperIsAuthoritative({'title': 'x'}), isFalse);
    expect(paperPendingNotice(2), contains('under review'));
  });

  test('project compare leaves blank fields empty', () {
    final lines = compareProjectMaps({'name': 'East'}, {'name': 'West'});
    expect(lines.last.right, 'Not entered');
    expect(lines.map((line) => '${line.left}${line.right}').join(), isNot(contains('%')));
  });
}
