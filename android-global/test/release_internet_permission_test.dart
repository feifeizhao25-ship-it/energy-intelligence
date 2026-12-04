// Release builds merge only src/main, not the debug/profile manifests used for hot reload.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('release manifest declares INTERNET, not only the debug manifest', () {
    final mainManifest = File('android/app/src/main/AndroidManifest.xml').readAsStringSync();
    final debugManifest = File('android/app/src/debug/AndroidManifest.xml').readAsStringSync();
    expect(mainManifest.contains('android.permission.INTERNET'), isTrue);
    expect(debugManifest.contains('android.permission.INTERNET'), isTrue);
    expect(mainManifest.contains('android.permission.RECORD_AUDIO'), isTrue);
  });
}
