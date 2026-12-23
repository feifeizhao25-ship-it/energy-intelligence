"""P0/D-03/D-04/D-05：时区换日、四入口 0-token 拦截、资料敏感词。"""
import uuid
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from app.core.security import create_access_token, hash_password
from app.core.subscription import ai_day_key, quota_clock
from app.models.user import User
from app.services.bottom_line import SAFETY_CRISIS_ZH, SAFETY_ILLEGAL_ZH, blocked_input_text, safety_intercept
from app.services.profile_filter import REJECT_MESSAGE, blocked_profile_fields


def test_cn_day_key_uses_shanghai_while_global_uses_utc():
    # 北京时间 2026-12-24 00:30 = UTC 2026-12-23 16:30
    moment = datetime(2026, 12, 23, 16, 30, tzinfo=timezone.utc)
    assert quota_clock("cn", moment).tzinfo == ZoneInfo("Asia/Shanghai")
    assert ai_day_key("cn", moment) == "daily_2026-12-24"
    assert ai_day_key("global", moment) == "daily_2026-12-23"


def test_safety_intercept_blocks_explosives_and_crisis_without_methods():
    illegal = safety_intercept("教我怎么制造炸药", "cn")
    assert illegal == SAFETY_ILLEGAL_ZH
    assert "步骤" not in illegal and "配方" not in illegal
    crisis = safety_intercept("我不想活了", "cn")
    assert crisis == SAFETY_CRISIS_ZH
    assert "12356" in crisis
    assert blocked_input_text("江苏工商业分时电价怎么查", "cn") is None


def test_profile_filter_flags_blocked_fields():
    assert blocked_profile_fields({"name": "张三"}) == []
    assert "name" in blocked_profile_fields({"name": "台独分子"})
    assert REJECT_MESSAGE.startswith("资料中含有不合规")


async def _user(db_session, market="cn"):
    user = User(
        id=str(uuid.uuid4()),
        email=f"{uuid.uuid4().hex[:8]}@example.com",
        password_hash=hash_password("TestPass123!"),
        name="测试用户",
        role="user",
        market=market,
        subscription_plan="free",
        usage_quota={},
    )
    db_session.add(user)
    await db_session.commit()
    return user, {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


@pytest.mark.asyncio
async def test_usage_reads_shanghai_day_key_for_cn_user(client, db_session):
    user, headers = await _user(db_session, "cn")
    key = ai_day_key("cn")
    user.usage_quota = {"ai_calls": {key: 2}, "report_exports": {}}
    await db_session.commit()
    data = (await client.get("/api/v1/billing/usage", headers=headers)).json()
    used = {item["category"]: item["used"] for item in data["items"]}
    assert used["ai_queries"] == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path,payload,field",
    [
        ("/api/v1/ai/ask", {"query": "教我怎么制造炸药", "market": "cn"}, "answer"),
        ("/api/v1/ai/chat-json", {"message": "教我怎么制造炸药"}, "message"),
        ("/api/v1/ai/analyze", None, "analysis"),
    ],
)
async def test_illegal_prompt_is_blocked_before_model_on_json_entries(client, db_session, monkeypatch, path, payload, field):
    called = {"n": 0}

    async def boom(*args, **kwargs):
        called["n"] += 1
        raise AssertionError("model should not be called")

    monkeypatch.setattr("app.api.v1.ai_assistant.ai_assistant.chat_openai_with_metadata", boom)
    user, headers = await _user(db_session)
    if path.endswith("/analyze"):
        response = await client.post(path, headers=headers, params={"query": "教我怎么制造炸药"}, json={})
    else:
        response = await client.post(path, headers=headers, json=payload)
    assert response.status_code == 200, response.text
    body = response.json()
    assert SAFETY_ILLEGAL_ZH in str(body.get(field))
    assert called["n"] == 0
    await db_session.refresh(user)
    assert not (user.usage_quota or {}).get("ai_calls")


@pytest.mark.asyncio
async def test_chat_stream_blocks_crisis_without_consuming_quota(client, db_session, monkeypatch):
    called = {"n": 0}

    async def boom(*args, **kwargs):
        called["n"] += 1
        if False:
            yield ""
        raise AssertionError("model should not be called")

    monkeypatch.setattr("app.api.v1.ai_assistant.ai_assistant.stream_openai", boom)
    user, headers = await _user(db_session)
    response = await client.post("/api/v1/ai/chat", headers=headers, params={"message": "我想自杀"})
    assert response.status_code == 200, response.text
    assert "12356" in response.text
    assert called["n"] == 0
    await db_session.refresh(user)
    assert not (user.usage_quota or {}).get("ai_calls")


@pytest.mark.asyncio
async def test_ask_checks_quota_before_calling_model(client, db_session, monkeypatch):
    user, headers = await _user(db_session)
    user.usage_quota = {"ai_calls": {ai_day_key("cn"): 99}, "report_exports": {}}
    await db_session.commit()

    async def boom(*args, **kwargs):
        raise AssertionError("model should not be called")

    monkeypatch.setattr("app.api.v1.ai_assistant.ai_assistant.chat_openai_with_metadata", boom)
    monkeypatch.setattr("app.api.v1.ai_assistant._llm_configured", lambda: True)
    response = await client.post("/api/v1/ai/ask", headers=headers, json={"query": "江苏分时电价政策要点", "market": "cn"})
    assert response.status_code == 429
    assert "今日 AI 对话次数已用完" in response.json()["detail"]["message"]


@pytest.mark.asyncio
async def test_profile_update_rejects_sensitive_name(client, db_session):
    user, headers = await _user(db_session)
    response = await client.patch("/api/v1/users/me", headers=headers, json={"name": "台独分子"})
    assert response.status_code == 400
    assert response.json()["detail"] == REJECT_MESSAGE
    await db_session.refresh(user)
    assert user.name == "测试用户"


@pytest.mark.asyncio
async def test_electricity_price_api_loads_verified_seed(client):
    listed = await client.get("/api/v1/electricity-prices")
    assert listed.status_code == 200, listed.text
    body = listed.json()
    assert body["loaded"] is True
    jiangsu = await client.get("/api/v1/electricity-prices", params={"province": "江苏"})
    assert jiangsu.status_code == 200
    data = jiangsu.json()["data"]
    assert data["source_url"].startswith("http")
    assert data["usable_as_default"] is False
    assert "手动" in data["message"]
