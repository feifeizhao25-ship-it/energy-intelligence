import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('the readme names EnergyIQ and is not the Flutter starter', () {
    final text = File('README.md').readAsStringSync();
    expect(text, contains('EnergyIQ'));
    expect(text, isNot(contains('starting point for a Flutter application')));
    expect(text, isNot(contains('A new Flutter project')));
  });
}
