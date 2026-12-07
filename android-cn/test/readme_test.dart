import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('说明文件是产品本身，不是 Flutter 模板', () {
    final text = File('README.md').readAsStringSync();
    expect(text, contains('新能源智库'));
    expect(text, isNot(contains('starting point for a Flutter application')));
    expect(text, isNot(contains('A new Flutter project')));
  });
}
