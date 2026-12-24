"""D-01：国内版 iOS 部署目标、Bundle ID、UIScene 与隐式引擎配置。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / "ios-cn" / "ios"


def test_iphoneos_deployment_target_is_15():
    text = (ROOT / "Runner.xcodeproj" / "project.pbxproj").read_text(encoding="utf-8")
    assert "IPHONEOS_DEPLOYMENT_TARGET = 13.0;" not in text
    assert text.count("IPHONEOS_DEPLOYMENT_TARGET = 15.0;") >= 3
    assert "PRODUCT_BUNDLE_IDENTIFIER = cn.xinnengyuan.app;" in text
    assert "com.example.energyApp" not in text


def test_podfile_forces_ios_15():
    text = (ROOT / "Podfile").read_text(encoding="utf-8")
    assert "platform :ios, '15.0'" in text
    assert "IPHONEOS_DEPLOYMENT_TARGET" in text
    assert "15.0" in text


def test_info_plist_has_uiscene_manifest():
    text = (ROOT / "Runner" / "Info.plist").read_text(encoding="utf-8")
    assert "UIApplicationSceneManifest" in text
    assert "FlutterSceneDelegate" in text
    assert "<string>Main</string>" in text
    assert "zh-Hans" in text


def test_app_delegate_registers_plugins_on_implicit_engine():
    text = (ROOT / "Runner" / "AppDelegate.swift").read_text(encoding="utf-8")
    assert "FlutterImplicitEngineDelegate" in text
    assert "didInitializeImplicitFlutterEngine" in text
    assert "GeneratedPluginRegistrant.register(with: engineBridge.pluginRegistry)" in text
