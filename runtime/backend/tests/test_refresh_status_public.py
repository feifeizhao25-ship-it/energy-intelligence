"""Refresh status stays pending review and records no reviewer."""

from pathlib import Path

from app.services.refresh_status_public import NOTE_ZH, public_refresh_status

LIBRARY = Path(__file__).resolve().parents[1] / "app/api/v1/library.py"


def test_domestic_status_has_no_reviewer_and_writes_nothing():
    status = public_refresh_status(
        {"generated_at": "2026-12-01", "total": 3, "counts": {"pending": 3}, "refresh_needed": ["a"]},
        english=False,
    )
    assert status["reviewer"] is None
    assert status["written_to_corpus"] is False
    assert status["refresh_needed_count"] == 1
    assert status["note"] == NOTE_ZH
    assert "已审核" not in status["note"]
    assert "已核验" not in status["note"]


def test_missing_report_stays_empty():
    status = public_refresh_status(None, english=False)
    assert status["total"] == 0
    assert status["reviewer"] is None
    assert status["written_to_corpus"] is False


def test_library_route_uses_the_public_status():
    text = LIBRARY.read_text(encoding="utf-8")
    assert '@router.get("/refresh-status")' in text
    assert "public_refresh_status" in text
