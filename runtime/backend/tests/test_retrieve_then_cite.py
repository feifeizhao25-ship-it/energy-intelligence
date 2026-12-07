"""REQ-E08: the model is prompted with the retrieved record, then the answer cites it as [S1]."""
import uuid

import pytest

from app.api.v1 import ai_assistant as routes
from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.services.rag_service import RAGHit

QUESTION = "Describe the interconnection study for plant QZ-17."


def _hit(market: str) -> RAGHit:
    if market == "global":
        return RAGHit(
            source_id="irs-2025-42",
            title="IRS Notice 2025-42",
            content="The notice states the construction window for the credit.",
            score=1.0,
            metadata={"source_org": "IRS", "year": "2025", "source_url": "https://www.irs.gov/notice-2025-42"},
        )
    return RAGHit(
        source_id="ndrc-136",
        title="发改价格〔2025〕136号",
        content="新能源上网电量原则上全部进入电力市场。",
        score=1.0,
        metadata={"source_org": "国家发展改革委", "year": "2025", "source_url": "https://www.ndrc.gov.cn/example"},
    )


async def _headers(db_session, market: str):
    user = User(
        id=str(uuid.uuid4()),
        email=f"{uuid.uuid4().hex[:8]}@example.com",
        password_hash=hash_password("TestPass123!"),
        name="cite",
        role="user",
        market=market,
        subscription_plan="free",
        usage_quota={},
    )
    db_session.add(user)
    await db_session.commit()
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


@pytest.mark.asyncio
@pytest.mark.parametrize("market", ["cn", "global"])
async def test_chat_retrieves_before_the_model_and_keeps_the_citation(client, db_session, monkeypatch, market):
    hit = _hit(market)
    seen = {}

    async def fake_chat(message, system_prompt, *, market):
        seen["prompt"] = system_prompt
        seen["message"] = message
        title = hit.title
        return {"content": f"The record is quoted here [S1] {title}.", "metadata": {"provider": "test"}}

    monkeypatch.setattr(routes, "_retrieve", lambda query, market: [hit])
    monkeypatch.setattr(routes.ai_assistant, "chat_openai_with_metadata", fake_chat)

    response = await client.post("/api/v1/ai/chat-json", headers=await _headers(db_session, market), json={"message": QUESTION})
    assert response.status_code == 200, response.text
    body = response.json()
    prompt = seen["prompt"]
    assert seen["message"] == QUESTION
    assert "[S1]" in prompt and hit.title in prompt and hit.content in prompt
    if market == "global":
        assert "cite as [S1]" in prompt
    else:
        assert "以 [S1]" in prompt
    assert "[S1]" in body["message"]
    basis = body["structured"]["basis"]
    assert [item["ref"] for item in basis] == ["S1"]
    assert basis[0]["title"] == hit.title
    assert body["grounding"]["status"] == "sourced"
    assert body["grounding"]["source_count"] == 1
