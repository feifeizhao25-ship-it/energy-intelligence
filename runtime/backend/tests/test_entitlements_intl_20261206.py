"""EnergyIQ entitlements are a separate registry, off by default, with no invented names or prices."""
import json

import pytest

from app.core.subscription import quotas_for_market
from app.services.entitlements_registry import load_intl_registry, load_registry


def test_intl_registry_is_structure_only_and_disabled():
    registry = load_intl_registry()
    assert registry["product"] == "EnergyIQ"
    assert registry["market"] == "global"
    assert registry["enabled"] is False
    for tier_id, tier in registry["tiers"].items():
        assert tier["name"] is None and tier["name_en"] is None, tier_id
        assert tier["purchasable"] is False
        assert tier["price"]["yearly_usd"] is None
        assert tier["price"]["monthly_usd"] is None
        assert "yearly_cny" not in tier["price"]
        assert all(value is None for value in tier["quotas"].values())
    dumped = json.dumps(registry)
    assert "cny" not in dumped.lower()


def test_domestic_registry_is_unchanged():
    assert load_registry()["product"] == "新能源智库"


def test_default_quotas_stay_on_the_domestic_table():
    assert quotas_for_market("cn")["free"]["ai_queries_per_day"] == 5
    assert quotas_for_market("global")["free"]["ai_queries_per_day"] == 5


def test_enabled_flag_without_numbers_refuses_to_invent_quotas(monkeypatch):
    from app.services import entitlements_registry as reg
    from app.services.entitlements_registry import EntitlementsRegistryError

    live = json.loads(json.dumps(load_intl_registry()))
    live["enabled"] = True
    monkeypatch.setattr(reg, "load_intl_registry", lambda path=reg.INTL_REGISTRY_PATH: live)
    monkeypatch.setattr(reg, "intl_registry_is_live", lambda: True)
    with pytest.raises(EntitlementsRegistryError):
        quotas_for_market("global")


@pytest.mark.asyncio
async def test_global_entitlements_advertise_the_disabled_registry(client):
    response = await client.get("/api/entitlements", headers={"X-App-Market": "global"})
    assert response.status_code == 200
    body = response.json()
    status = body["international_entitlements"]
    assert status["enabled"] is False
    assert status["product"] == "EnergyIQ"
    assert status["tier_names"] == "pending"
    assert status["prices"] == "pending"
    text = json.dumps(body, ensure_ascii=False)
    assert "cny" not in text.lower()
    assert "新能源" not in text
