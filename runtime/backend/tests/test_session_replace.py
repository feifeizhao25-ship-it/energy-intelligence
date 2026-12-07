"""A new sign-in replaces the session that was already open. The magic-link code works once."""
import uuid

import pytest


@pytest.mark.asyncio
async def test_login_replaces_the_previous_session(client):
    email = f"sess_{uuid.uuid4().hex[:8]}@example.com"
    registered = await client.post("/api/v1/auth/register", json={
        "name": "Session", "email": email, "password": "TestPass123!",
    })
    assert registered.status_code == 201
    first = registered.json()["data"]["access_token"]
    assert (await client.get("/api/v1/privacy/consent", headers={"Authorization": f"Bearer {first}"})).status_code == 200

    logged = await client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass123!"})
    assert logged.status_code == 200
    second = logged.json()["data"]["access_token"]
    assert (await client.get("/api/v1/privacy/consent", headers={"Authorization": f"Bearer {first}"})).status_code == 401
    assert (await client.get("/api/v1/privacy/consent", headers={"Authorization": f"Bearer {second}"})).status_code == 200


@pytest.mark.asyncio
async def test_magic_link_code_signs_in_once_and_replaces_the_session(client, monkeypatch):
    email = f"magic_{uuid.uuid4().hex[:8]}@example.com"
    registered = await client.post("/api/v1/auth/register", json={
        "name": "Magic", "email": email, "password": "TestPass123!", "market": "global", "data_transfer_consent": True,
    })
    assert registered.status_code == 201
    first = registered.json()["data"]["access_token"]
    sent = {}

    import sys
    import types

    module = types.ModuleType("app.services.notification_service")

    class _Mail:
        async def send_email(self, *args, **kwargs):
            sent["code"] = kwargs["template_vars"]["code"]

    module.notification_service = _Mail()
    monkeypatch.setitem(sys.modules, "app.services.notification_service", module)
    asked = await client.post("/api/v1/auth/magic-link", json={"email": email})
    assert asked.status_code == 202
    assert sent["code"] and len(sent["code"]) > 8

    verified = await client.post("/api/v1/auth/magic-link/verify", json={"token": sent["code"]})
    assert verified.status_code == 200
    second = verified.json()["data"]["access_token"]
    assert (await client.get("/api/v1/privacy/consent", headers={"Authorization": f"Bearer {first}"})).status_code == 401
    assert (await client.get("/api/v1/privacy/consent", headers={"Authorization": f"Bearer {second}"})).status_code == 200

    again = await client.post("/api/v1/auth/magic-link/verify", json={"token": sent["code"]})
    assert again.status_code == 401
    assert again.json()["detail"] == "This sign-in link is invalid or already used."
