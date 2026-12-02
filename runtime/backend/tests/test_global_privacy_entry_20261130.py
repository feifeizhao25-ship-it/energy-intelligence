"""智7：国际版补 Cookie 选择和账号操作入口，不改已公开的法律页。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_live_legal_pages_keep_their_age_line():
    privacy = (ROOT / "runtime/web-int/src/app/privacy/page.tsx").read_text(encoding="utf-8")
    terms = (ROOT / "runtime/web-int/src/app/terms/page.tsx").read_text(encoding="utf-8")
    assert "at least 16" in privacy
    assert "at least 16" in terms
    assert "草稿" not in privacy


def test_both_english_frontends_expose_cookie_choice_and_account_tools():
    energyiq_layout = (ROOT / "web-global/src/app/layout.tsx").read_text(encoding="utf-8")
    energyiq_settings = (ROOT / "web-global/src/pages/SettingsPage.tsx").read_text(encoding="utf-8")
    global_layout = (ROOT / "runtime/web-int/src/app/layout.tsx").read_text(encoding="utf-8")
    account = (ROOT / "runtime/web-int/src/app/account/page.tsx").read_text(encoding="utf-8")
    assert "CookieChoiceBar" in energyiq_layout
    assert "AccountDataActions" in energyiq_settings
    assert "CookieChoice" in global_layout
    assert "Download my data" in account
    assert "Delete this account" in account
    assert "Session only" in (ROOT / "web-global/src/components/CookieChoiceBar.tsx").read_text(encoding="utf-8")
    assert "Keep session only" in (ROOT / "runtime/web-int/src/app/cookie-choice.tsx").read_text(encoding="utf-8")
