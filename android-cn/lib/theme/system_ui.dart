import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// 浅色页用深色状态栏图标，深色页用浅色图标。
/// iOS 的 [SystemUiOverlayStyle.statusBarBrightness] 表示背景亮度：浅底用 light，深底用 dark。
SystemUiOverlayStyle eiOverlayForSurface({required bool lightSurface}) {
  if (lightSurface) {
    return const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.dark,
      statusBarBrightness: Brightness.light,
      systemNavigationBarColor: Color(0xFFF8FAFC),
      systemNavigationBarIconBrightness: Brightness.dark,
    );
  }
  return const SystemUiOverlayStyle(
    statusBarColor: Colors.transparent,
    statusBarIconBrightness: Brightness.light,
    statusBarBrightness: Brightness.dark,
    systemNavigationBarColor: Color(0xFF0F172A),
    systemNavigationBarIconBrightness: Brightness.light,
  );
}

SystemUiOverlayStyle eiOverlayForBrightness(Brightness brightness) {
  return eiOverlayForSurface(lightSurface: brightness == Brightness.light);
}

/// 蓝色顶栏属于深色背景，状态栏文字用浅色。
const SystemUiOverlayStyle eiDarkAppBarOverlay = SystemUiOverlayStyle(
  statusBarColor: Colors.transparent,
  statusBarIconBrightness: Brightness.light,
  statusBarBrightness: Brightness.dark,
  systemNavigationBarColor: Color(0xFFF8FAFC),
  systemNavigationBarIconBrightness: Brightness.dark,
);
