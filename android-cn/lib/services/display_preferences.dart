import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// 大字与通俗显示。开关写入本机，启动后继续生效。
class DisplayPreferences extends ChangeNotifier {
  DisplayPreferences._();
  static final DisplayPreferences instance = DisplayPreferences._();

  static const _largeKey = 'cn_large_text';
  static const _plainKey = 'cn_plain_mode';

  bool largeText = false;
  bool plainMode = false;

  Future<void> load() async {
    final prefs = await SharedPreferences.getInstance();
    largeText = prefs.getBool(_largeKey) ?? false;
    plainMode = prefs.getBool(_plainKey) ?? false;
    notifyListeners();
  }

  Future<void> setLargeText(bool value) async {
    largeText = value;
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_largeKey, value);
  }

  Future<void> setPlainMode(bool value) async {
    plainMode = value;
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_plainKey, value);
  }
}
