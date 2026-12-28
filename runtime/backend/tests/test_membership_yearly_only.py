"""会员单一事实源 = entitlements.json 锁定六档价格；月付仅对有月价的档位开放。"""
import json
import pathlib
from decimal import Decimal

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
REG = json.loads((ROOT / "data/entitlements.json").read_text())


def test_five_yearly_tiers_single_source():
    assert REG["tier_order"] == ["free", "pro", "maintenance", "full", "team", "enterprise"]
    prices = {k: REG["tiers"][k]["price"]["yearly_cny"] for k in REG["tier_order"]}
    assert prices == {
        "free": 0, "pro": 1980, "maintenance": 2980, "full": 3980, "team": 9800, "enterprise": 38000,
    }
    monthly = {k: REG["tiers"][k]["price"]["monthly_cny"] for k in REG["tier_order"]}
    assert monthly == {
        "free": 0, "pro": 198, "maintenance": 298, "full": 398, "team": 0, "enterprise": 0,
    }
    assert REG["tiers"]["maintenance"]["purchasable"] is True
    web = json.loads((ROOT.parent / "web/src/lib/entitlements/entitlements.json").read_text())
    assert web == REG


def test_alipay_price_yearly_only():
    from app.services.alipay_service import alipay_service
    assert alipay_service.price_for("pro", "yearly") == Decimal("1980.00")
    assert alipay_service.price_for("pro", "monthly") == Decimal("198.00")
    with pytest.raises(ValueError):
        alipay_service.price_for("team", "monthly")
    assert alipay_service.price_for("maintenance", "yearly") == Decimal("2980.00")
