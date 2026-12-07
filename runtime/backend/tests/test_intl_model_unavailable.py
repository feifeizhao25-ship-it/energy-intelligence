"""EnergyIQ must not dress up a missing model as a normal answer."""

import uuid

import pytest

from app.api.v1.ai_assistant import ai_assistant
from app.core.security import create_access_token
from app.models.user import User
from app.utils.security import get_password_hash


@pytest.mark.asyncio
async def test_global_chat_without_a_model_returns_model_unavailable(client, db_session, monkeypatch):
    async def unavailable(*args, **kwargs):
        raise RuntimeError("Global AI provider is not configured")

    monkeypatch.setattr(ai_assistant, "chat_openai_with_metadata", unavailable)
    user = User(
        id=str(uuid.uuid4()),
        email=f"g-{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("Passw0rd!x"),
        name="Global tester",
        role="user",
        market="global",
        subscription_plan="pro",
        usage_quota={"ai_calls": {}, "report_exports": {}},
    )
    db_session.add(user)
    await db_session.commit()
    headers = {"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    response = await client.post(
        "/api/v1/ai/chat-json",
        headers=headers,
        json={"message": "zzzz nothing matches qqqq"},
    )
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["error"] == "MODEL_UNAVAILABLE"
    assert detail["status"] == "model_unavailable"
    assert detail["message"] == "The model is not available. No answer was generated."
    assert "No data available" not in response.text


@pytest.mark.asyncio
async def test_global_ask_without_a_model_is_not_a_library_miss(client, db_session, monkeypatch):
    monkeypatch.setattr("app.api.v1.ai_assistant._llm_configured", lambda: False)
    user = User(
        id=str(uuid.uuid4()),
        email=f"g-{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("Passw0rd!x"),
        name="Global tester",
        role="user",
        market="global",
        subscription_plan="pro",
        usage_quota={"ai_calls": {}, "report_exports": {}},
    )
    db_session.add(user)
    await db_session.commit()
    headers = {"Authorization": f"Bearer {create_access_token(str(user.id))}", "X-App-Market": "global"}
    response = await client.post(
        "/api/v1/ai/ask",
        headers=headers,
        json={"query": "zzzz nothing matches qqqq", "market": "global"},
    )
    assert response.status_code == 503
    assert response.json()["detail"]["status"] == "model_unavailable"
    assert "No data available" not in response.text
