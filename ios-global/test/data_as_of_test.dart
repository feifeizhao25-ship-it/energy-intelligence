import 'package:energy_global_ios/features/data_as_of.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a missing source date is stated and not invented', () {
    expect(dataAsOfLine(null), 'Data as of: the sources do not state a date.');
    expect(dataAsOfLine({'basis': []}), 'Data as of: the sources do not state a date.');
  });

  test('the latest stated source date is copied', () {
    expect(
      dataAsOfLine({'basis': [{'published_at': '2024-01-02'}, {'retrieved_at': '2024-09-01'}]}),
      'Data as of: 2024-09-01.',
    );
  });
}
