"""Locked CN membership prices on GET /api/v1/billing/plans."""
import pytest

LOCKED = {
    "free": ("免费版", 0, 0),
    "pro": ("专业版", 198, 1980),
    "maintenance": ("运维版", 298, 2980),
    "full": ("全能版", 398, 3980),
    "team": ("团队版", 0, 9800),
    "enterprise": ("企业版", 0, 38000),
}


@pytest.mark.asyncio
async def test_billing_plans_match_locked_owner_prices(client):
    response = await client.get("/api/v1/billing/plans")
    assert response.status_code == 200
    plans = response.json()["data"]["plans"]
    assert [p["id"] for p in plans] == list(LOCKED)
    for plan in plans:
        name, monthly, yearly = LOCKED[plan["id"]]
        assert plan["name"] == name
        assert plan["currency"] == "CNY"
        assert plan["monthly_price_cny"] == monthly
        assert plan["yearly_price_cny"] == yearly
        assert plan["yearly_price_cents"] == yearly * 100
        assert plan["monthly_price_cents"] == monthly * 100
        assert plan["price_cents"] == yearly * 100
        assert plan["features"], plan["id"]
