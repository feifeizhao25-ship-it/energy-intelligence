"""EnergyIQ auth failures are English. The domestic message stays Chinese."""

import pytest


@pytest.mark.asyncio
async def test_invalid_token_is_english_for_the_international_client(client):
    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer not-a-real-token", "X-App-Market": "global"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Your session expired. Please sign in again."


@pytest.mark.asyncio
async def test_invalid_token_stays_chinese_on_the_domestic_edition(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "APP_EDITION", "cn")
    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "登录已失效，请重新登录"


@pytest.mark.asyncio
async def test_global_header_is_english_even_on_a_domestic_process(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "APP_EDITION", "cn")
    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer not-a-real-token", "X-App-Market": "global"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Your session expired. Please sign in again."
