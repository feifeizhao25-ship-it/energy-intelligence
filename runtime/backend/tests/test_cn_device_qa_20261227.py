"""2026-12-27 国内版真机验收：未审核资料不可见，注册必须同意协议并确认年龄。"""
import uuid

import pytest

from app.library import store


CN_REGISTER = {
    "name": "验收用户",
    "password": "Test1234!",
    "agreed_terms": True,
    "age_confirmed": True,
}


@pytest.mark.asyncio
async def test_cn_register_requires_terms_and_age(client):
    email = f"gate_{uuid.uuid4().hex[:8]}@test.com"
    missing_terms = await client.post("/api/v1/auth/register", json={
        "name": "验收用户", "email": email, "password": "Test1234!", "age_confirmed": True,
    })
    assert missing_terms.status_code == 400, missing_terms.text
    assert "用户协议" in missing_terms.text and "隐私政策" in missing_terms.text

    missing_age = await client.post("/api/v1/auth/register", json={
        "name": "验收用户", "email": email, "password": "Test1234!", "agreed_terms": True,
    })
    assert missing_age.status_code == 400, missing_age.text
    assert "16 周岁" in missing_age.text

    alias_ok = await client.post("/api/v1/auth/register", json={
        **CN_REGISTER,
        "email": f"alias_{uuid.uuid4().hex[:8]}@test.com",
        "agreed_terms": False,
        "accepted_policies": True,
    })
    assert alias_ok.status_code == 201, alias_ok.text

    ok = await client.post("/api/v1/auth/register", json={**CN_REGISTER, "email": email})
    assert ok.status_code == 201, ok.text


@pytest.mark.asyncio
async def test_global_register_does_not_require_cn_age_gate(client):
    response = await client.post("/api/v1/auth/register", json={
        "name": "Global User",
        "email": f"global_{uuid.uuid4().hex[:8]}@test.com",
        "password": "Test1234!",
        "market": "global",
        "data_transfer_consent": True,
    })
    assert response.status_code == 201, response.text


@pytest.mark.asyncio
async def test_sms_signup_requires_terms_and_age(client, monkeypatch):
    from app.api.v1 import auth as auth_api

    async def fake_read(_phone):
        return "123456"

    async def fake_drop(_phone):
        return None

    monkeypatch.setattr(auth_api, "_read_sms_code", fake_read)
    monkeypatch.setattr(auth_api, "_drop_sms_code", fake_drop)

    refused = await client.post("/api/v1/auth/sms/login", json={
        "phone": "13900002222", "code": "123456", "consent": True,
    })
    assert refused.status_code == 400, refused.text
    assert "用户协议" in refused.text or "隐私政策" in refused.text

    no_age = await client.post("/api/v1/auth/sms/login", json={
        "phone": "13900002222", "code": "123456", "consent": True, "agreed_terms": True,
    })
    assert no_age.status_code == 400, no_age.text
    assert "16 周岁" in no_age.text

    created = await client.post("/api/v1/auth/sms/login", json={
        "phone": "13900002222",
        "code": "123456",
        "consent": True,
        "agreed_terms": True,
        "age_confirmed": True,
    })
    assert created.status_code == 200, created.text

    again = await client.post("/api/v1/auth/sms/login", json={
        "phone": "13900002222", "code": "123456", "consent": True,
    })
    assert again.status_code == 200, again.text


@pytest.mark.asyncio
async def test_ordinary_user_cannot_see_pending_library_or_review_queue(client, auth_headers, monkeypatch):
    monkeypatch.setenv("ENERGY_LIBRARY_SHOW_PENDING", "1")
    pending = [
        entry for entry in store.load_document("cn")["entries"]
        if entry.get("review_status") in {"待审核", "Pending review"}
    ]
    assert pending, "fixture library should still contain pending entries"
    sample = pending[0]

    listing = await client.get("/api/v1/library/entries", headers=auth_headers)
    assert listing.status_code == 200, listing.text
    payload = listing.json()["data"]
    blob = listing.text
    assert payload["entries"] == []
    assert payload["preview_pending"] is False
    assert sample["title"] not in blob
    source = sample.get("source") or {}
    if source.get("title"):
        assert source["title"] not in blob
    if sample.get("summary"):
        assert sample["summary"] not in blob

    detail = await client.get(f"/api/v1/library/entries/{sample['id']}", headers=auth_headers)
    assert detail.status_code == 404
    assert sample["title"] not in detail.text

    feed = await client.get("/api/v1/library/feed", headers=auth_headers)
    assert feed.status_code == 200
    assert sample["title"] not in feed.text

    queue = await client.get("/api/v1/library/review-queue", headers=auth_headers)
    assert queue.status_code == 403
    assert sample["title"] not in queue.text
    assert "source_url" not in queue.text

    admin = await client.get("/api/v1/library/admin/pending", headers=auth_headers)
    assert admin.status_code == 404
    assert sample["title"] not in admin.text
