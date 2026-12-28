"""会员六档对齐 + 流式 /ai/chat 配额。"""
import json
import uuid
from pathlib import Path

import pytest

from app.api.v1.ai_assistant import ai_assistant
from app.core.security import create_access_token
from app.utils.security import get_password_hash
from app.core.subscription import ENTITLEMENTS, LEGACY_TIERS, PLAN_QUOTAS, TIER_ORDER
from app.models.user import User

ROOT = Path(__file__).resolve().parents[2]
BACKEND_REG = ROOT / "backend" / "data" / "entitlements.json"
WEB_REG = ROOT / "web" / "src" / "lib" / "entitlements" / "entitlements.json"


def test_five_tiers_and_prices():
    reg = json.loads(BACKEND_REG.read_text("utf-8"))
    assert TIER_ORDER == ["free", "pro", "maintenance", "full", "team", "enterprise"]
    prices = [reg["tiers"][t]["price"]["yearly_cny"] for t in TIER_ORDER]
    assert prices == [0, 1980, 2980, 3980, 9800, 38000]
    monthly = [reg["tiers"][t]["price"]["monthly_cny"] for t in TIER_ORDER]
    assert monthly == [0, 198, 298, 398, 0, 0]
    assert LEGACY_TIERS == []
    assert reg["tiers"]["maintenance"]["purchasable"] is True
    assert [reg["tiers"][t]["name"] for t in TIER_ORDER] == [
        "免费版", "专业版", "运维版", "全能版", "团队版", "企业版",
    ]


def test_web_and_backend_registry_identical():
    assert BACKEND_REG.read_bytes() == WEB_REG.read_bytes()


def test_excel_ppt_and_seats_follow_0s2():
    reg = json.loads(BACKEND_REG.read_text("utf-8"))
    assert reg["tiers"]["full"]["collaboration"]["team_seats"] == 3
    assert reg["tiers"]["team"]["collaboration"]["team_seats"] == 10
    assert reg["tiers"]["enterprise"]["collaboration"]["team_seats"] == 10
    assert reg["tiers"]["enterprise"]["collaboration"]["sso"] is False
    assert reg["tiers"]["enterprise"]["collaboration"]["white_label"] is False
    assert "xlsx" in reg["tiers"]["full"]["export"]["formats"]
    assert "pptx" in reg["tiers"]["enterprise"]["export"]["formats"]
    assert "xlsx" not in reg["tiers"]["free"]["export"]["formats"]
    assert "xlsx" not in reg["tiers"]["pro"]["export"]["formats"]
    assert all(reg["feature_flags"].values())
    assert "5 人" not in reg["tiers"]["team"]["description"]
    assert "白标" not in " ".join(reg["tiers"]["enterprise"]["features_zh"])


def test_matrix_values_from_pricing_table():
    assert PLAN_QUOTAS["free"]["ai_queries_per_day"] == 5
    assert PLAN_QUOTAS["pro"]["max_projects"] == 30
    assert PLAN_QUOTAS["full"]["ai_queries_per_day"] == 300
    assert PLAN_QUOTAS["team"]["ai_queries_per_day"] == 1500
    assert ENTITLEMENTS["team"]["team_seats"] == 10


async def _free_user(db_session):
    user = User(
        id=str(uuid.uuid4()), phone=f"139{uuid.uuid4().hex[:8]}",
        password_hash=get_password_hash("TestPass123!"), name="免费用户", role="user",
        market="cn", subscription_plan="free", usage_quota={"ai_calls": {}, "report_exports": {}},
    )
    db_session.add(user)
    await db_session.commit()
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


@pytest.mark.asyncio
async def test_stream_chat_enforces_quota(client, db_session, monkeypatch):
    headers = await _free_user(db_session)

    async def ok_stream(message, system_prompt, *, market="cn"):
        yield "可核验的说明"

    monkeypatch.setattr(ai_assistant, "stream_openai", ok_stream)
    for i in range(5):
        r = await client.post("/api/v1/ai/chat", params={"message": f"光伏容量因子 {i}"}, headers=headers)
        assert r.status_code == 200, r.text
        assert "[DONE]" in r.text
    r = await client.post("/api/v1/ai/chat", params={"message": "第6次"}, headers=headers)
    assert r.status_code == 429
    assert "升级" in json.dumps(r.json(), ensure_ascii=False)


@pytest.mark.asyncio
async def test_stream_chat_empty_output_not_charged(client, db_session, monkeypatch):
    headers = await _free_user(db_session)

    async def empty_stream(message, system_prompt, *, market="cn"):
        if False:
            yield ""

    monkeypatch.setattr(ai_assistant, "stream_openai", empty_stream)
    for _ in range(7):
        r = await client.post("/api/v1/ai/chat", params={"message": "x"}, headers=headers)
        assert r.status_code == 200


def test_locked_plan_prices_are_purchasable():
    from app.services.alipay_service import alipay_service
    assert str(alipay_service.price_for("maintenance", "yearly")) == "2980.00"
    assert str(alipay_service.price_for("maintenance", "monthly")) == "298.00"
    assert str(alipay_service.price_for("full", "yearly")) == "3980.00"
    assert str(alipay_service.price_for("full", "monthly")) == "398.00"
    assert str(alipay_service.price_for("pro", "monthly")) == "198.00"
