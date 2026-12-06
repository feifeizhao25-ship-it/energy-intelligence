import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/library/library_freshness.dart';

void main() {
  test('freshness codes explain the review window and unknown codes stay blank', () {
    expect(libraryFreshnessLine('current'), '时效：在复核期内');
    expect(libraryFreshnessLine('review_recommended'), '时效：接近复核期限，请对照原文');
    expect(libraryFreshnessLine('stale'), '时效：已超过复核期限，请对照原文');
    expect(libraryFreshnessLine(''), '');
    expect(libraryFreshnessLine('已核验'), '');
  });
}
