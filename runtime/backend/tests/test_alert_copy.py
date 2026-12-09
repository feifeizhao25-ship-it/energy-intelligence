"""Alert sentences follow APP_EDITION. The price section still lists nothing."""

from pathlib import Path

from app.services.alert_copy import PRICE_EN, PRICE_ZH, alert_text

ROOT = Path(__file__).resolve().parents[1]
ALERTS = (ROOT / "app/api/v1/alerts.py").read_text(encoding="utf-8")


def test_domestic_copy_stays_chinese():
    assert alert_text("price", "cn") == PRICE_ZH
    assert alert_text("plan", "cn") == "当前套餐不含政策提醒"
    assert alert_text("topic", "cn") == "主题过长"
    assert alert_text("missing", "cn") == "提醒不存在或无权访问"


def test_international_copy_is_english():
    for edition in ("global", "energyiq", ""):
        text = alert_text("price", edition)
        assert text == PRICE_EN
        assert "没有" not in text
    assert alert_text("price", "CN") == PRICE_ZH
    assert "没有" not in alert_text("plan", "global")
    assert "没有" not in alert_text("missing", "global")
    assert alert_text("topic", "global") == "Topic is too long."


def test_router_asks_for_the_edition_and_does_not_hardcode_one_language():
    assert "alert_text(" in ALERTS
    assert "_PRICE_UNAVAILABLE" not in ALERTS
    assert "当前套餐不含政策提醒" not in ALERTS
    assert "available\": False" in ALERTS or '"available": False' in ALERTS
