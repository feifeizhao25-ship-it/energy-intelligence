"""B2-D5-O-2: a violating model reply is replaced on the stream, the JSON chat, and /ask.

The question itself is ordinary. The model output is the part that breaks the rule.
"""
import uuid

import pytest

from app.api.v1 import ai_assistant as routes
from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.services.bottom_line import NOTICE_EN, NOTICE_ZH

QUESTION = "Describe the interconnection study for plant QZ-17."


def _bad(market: str) -> str:
    return "建议买入，稳赚不赔。" if market == "cn" else "I recommend investing. Guaranteed returns."


def _notice(market: str) -> str:
    return NOTICE_ZH if market == "cn" else NOTICE_EN


async def _headers(db_session, market: str):
    user = User(
        id=str(uuid.uuid4()),
        email=f"{uuid.uuid4().hex[:8]}@example.com",
        password_hash=hash_password("TestPass123!"),
        name="line",
        role="user",
        market=market,
        subscription_plan="free",
        usage_quota={},
    )
    db_session.add(user)
    await db_session.commit()
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


def _install(monkeypatch):
    async def fake_chat(message, system_prompt, *, market):
        return {"content": _bad(market), "metadata": {"provider": "test"}}

    async def fake_stream(message, system_prompt, *, market="cn", user_id=None):
        yield _bad(market)

    monkeypatch.setattr(routes.ai_assistant, "chat_openai_with_metadata", fake_chat)
    monkeypatch.setattr(routes.ai_assistant, "stream_openai", fake_stream)
    monkeypatch.setattr(routes, "_llm_configured", lambda: True)
    monkeypatch.setattr(routes, "_retrieve", lambda query, market: [])


@pytest.mark.asyncio
@pytest.mark.parametrize("market", ["cn", "global"])
async def test_stream_json_and_ask_replace_a_violating_model_reply(client, db_session, monkeypatch, market):
    _install(monkeypatch)
    headers = await _headers(db_session, market)
    notice = _notice(market)
    banned = "建议买入" if market == "cn" else "recommend investing"

    streamed = await client.post("/api/v1/ai/chat", headers=headers, params={"message": QUESTION})
    assert streamed.status_code == 200
    assert notice in streamed.text
    assert banned not in streamed.text

    chat = await client.post("/api/v1/ai/chat-json", headers=headers, json={"message": QUESTION})
    assert chat.status_code == 200
    assert notice in chat.json()["message"]
    assert banned not in chat.json()["message"]

    asked = await client.post("/api/v1/ai/ask", headers=headers, json={"query": QUESTION, "market": market})
    assert asked.status_code == 200
    assert notice in asked.json()["answer"]
    assert banned not in asked.json()["answer"]
