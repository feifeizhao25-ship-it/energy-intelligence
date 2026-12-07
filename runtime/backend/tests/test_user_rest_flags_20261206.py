"""企业版和趋势默认隐藏。注册表文件仍保留企业版。"""
import pytest

from app.services.entitlements_registry import load_registry


def test_registry_file_still_contains_enterprise():
    assert "enterprise" in load_registry()["tiers"]


@pytest.mark.asyncio
async def test_public_catalog_hides_enterprise_until_the_switch_is_on(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "SHOW_ENTERPRISE", "0")
    hidden = (await client.get("/api/entitlements")).json()
    assert "enterprise" not in hidden["tiers"]
    plans = (await client.get("/api/v1/billing/plans")).json()["data"]["plans"]
    assert all(plan["id"] != "enterprise" for plan in plans)

    monkeypatch.setattr(settings, "SHOW_ENTERPRISE", "1")
    shown = (await client.get("/api/entitlements")).json()
    assert "enterprise" in shown["tiers"]


@pytest.mark.asyncio
async def test_trends_stay_closed_without_numbers(client, auth_headers, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "SHOW_TRENDS", "0")
    response = await client.get("/api/v1/research/trends?metric=lcoe_solar", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] is False
    assert body["series"] == []
    assert "未审核" in body["notice"]
