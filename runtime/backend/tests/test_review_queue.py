"""Read-only review queue, candidate ingest format, and weekly overdue alert."""
from datetime import date
from pathlib import Path

import pytest

from app.services.citation_record import is_blocked_from_retrieval
from app.services.rag_candidates import (
    CATEGORIES,
    candidate_as_blocked_source,
    load_pending_candidates,
    validate_candidate,
)
from app.services.rag_sources import REGISTRY_PATH, SourceRegistry
from app.services.review_queue import build_review_queue, overdue_alert

ROOT = Path(__file__).resolve().parents[1]


def test_candidates_cover_required_categories_and_stay_pending():
    records = load_pending_candidates()
    assert {row["category"] for row in records} == set(CATEGORIES)
    for row in records:
        assert row["status"] == "待审核"
        assert row["review_status"] == "待审核"
        assert row["reviewer"] == ""
        assert row["usable_for_conclusion"] is False
        assert "已审核" not in row["status"]
        assert validate_candidate(row) == []
        blocked = candidate_as_blocked_source(row)
        assert is_blocked_from_retrieval(blocked)


def test_candidate_format_rejects_reviewed_or_named_reviewer():
    base = load_pending_candidates()[0]
    reviewed = {**base, "status": "已审核", "review_status": "已审核"}
    assert any("待审核" in item for item in validate_candidate(reviewed))
    named = {**base, "reviewer": "不应代填"}
    assert any("reviewer" in item for item in validate_candidate(named))


def test_review_queue_lists_overdue_pending_and_missing_second_source():
    before = REGISTRY_PATH.read_bytes()
    queue = build_review_queue(today=date.today())
    assert queue["read_only"] is True
    assert queue["auto_approve"] is False
    assert queue["reviewer_filled"] is False
    reasons = {reason for item in queue["items"] for reason in item["reasons"]}
    assert {"overdue", "pending_review", "missing_second_source"} <= reasons
    assert queue["counts"]["overdue"] >= 1
    assert all(item.get("auto_approved") is False for item in queue["items"])
    assert all(item.get("reviewer") == "" for item in queue["items"])
    assert REGISTRY_PATH.read_bytes() == before
    registry = SourceRegistry.from_file()
    assert registry.get("policy-cn-136")["last_verified_at"] == "2026-10-15"


def test_overdue_alert_triggers_on_live_registry():
    alert = overdue_alert(today=date.today())
    assert alert["stale_count"] >= 20
    assert alert["alert"] is True
    assert alert["message"].startswith("ALERT:")


@pytest.mark.asyncio
async def test_review_queue_endpoint_is_read_only(client, auth_headers, db_session, monkeypatch):
    from app.core.security import create_access_token
    from app.models.user import User
    from app.utils.security import get_password_hash

    before = REGISTRY_PATH.read_bytes()
    ordinary = await client.get("/api/v1/library/review-queue", headers=auth_headers)
    assert ordinary.status_code == 403, ordinary.text
    ordinary_text = ordinary.text
    assert "待审核" not in ordinary_text
    assert "title" not in ordinary_text

    reviewer = User(
        id="reviewer-1",
        phone="13900001111",
        password_hash=get_password_hash("TestPass123!"),
        name="审核员",
        role="user",
        market="cn",
    )
    db_session.add(reviewer)
    await db_session.commit()
    monkeypatch.setenv("POLICY_REVIEWERS", "reviewer-1")
    headers = {"Authorization": f"Bearer {create_access_token(reviewer.id)}"}
    response = await client.get("/api/v1/library/review-queue", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["code"] == 0
    data = body["data"]
    assert data["read_only"] is True
    assert data["auto_approve"] is False
    assert data["counts"]["total"] >= 1
    assert "items" in data
    denied = await client.post("/api/v1/library/review-queue", headers=headers)
    assert denied.status_code in {405, 404, 401}
    assert REGISTRY_PATH.read_bytes() == before
    anonymous = await client.get("/api/v1/library/review-queue")
    assert anonymous.status_code == 401
