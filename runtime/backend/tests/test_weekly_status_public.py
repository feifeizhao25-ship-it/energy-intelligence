"""Weekly status reports counts only. It does not publish a score or a reviewer."""

import json
from pathlib import Path

from app.services.weekly_status_public import load_weekly_manifest, public_weekly_status

LIBRARY = Path(__file__).resolve().parents[1] / "app/api/v1/library.py"


def test_real_catalog_is_pending_and_does_not_echo_factor_text():
    status = public_weekly_status(load_weekly_manifest(), english=True)
    encoded = json.dumps(status)
    assert status["reviewer"] is None
    assert status["written_to_corpus"] is False
    assert status["review_status"] == "pending review"
    assert status["source_count"] > 0
    assert status["unresolved_conflict_count"] >= 1
    assert "0.5306" not in encoded
    assert "http" not in encoded
    assert "verified" not in status["note"].lower()
    assert "已审核" not in status["note"]


def test_domestic_note_and_missing_file():
    assert public_weekly_status({}, english=False)["note"].startswith("周报候选")
    assert public_weekly_status(None, english=True)["source_count"] == 0
    missing = public_weekly_status(load_weekly_manifest(Path("/tmp/does-not-exist-weekly.json")), english=True)
    assert missing["source_count"] == 0
    assert missing["reviewer"] is None


def test_route_is_mounted_on_the_library():
    text = LIBRARY.read_text(encoding="utf-8")
    assert '@router.get("/weekly-status")' in text
    assert "public_weekly_status" in text
