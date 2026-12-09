"""Automatic supplement does not publish into the knowledge base."""

from pathlib import Path

from app.services.supplement_status_public import NOTE_EN, public_supplement_status

ROOT = Path(__file__).resolve().parents[1]
LOOP = (ROOT / "app/tasks/domestic_loops.py").read_text(encoding="utf-8")
LIBRARY = (ROOT / "app/api/v1/library.py").read_text(encoding="utf-8")


def test_status_records_no_reviewer():
    status = public_supplement_status(english=True)
    assert status["automatic"] is False
    assert status["written_to_corpus"] is False
    assert status["reviewer"] is None
    assert status["note"] == NOTE_EN
    assert "verified" not in status["note"].lower()
    assert "已审核" not in public_supplement_status(english=False)["note"]


def test_scheduled_refresh_only_reports():
    start = LOOP.index("def rag_refresh")
    end = LOOP.index("def rag_monthly_review")
    body = LOOP[start:end]
    assert "report_only" in body
    assert "evidence_status" not in body
    assert '@router.get("/supplement-status")' in LIBRARY
