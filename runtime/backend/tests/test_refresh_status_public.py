"""Refresh status does not claim a review or write into the knowledge base."""
from app.services.refresh_status_public import NOTE_EN, NOTE_ZH, public_refresh_status


def test_english_status_is_pending_and_unwritten():
    body = public_refresh_status({
        "generated_at": "2026-12-01",
        "total": 4,
        "counts": {"stale": 1},
        "refresh_needed": ["a", "b"],
        "registry_path": "/secret/registry.json",
    }, english=True)
    assert body["reviewer"] is None
    assert body["written_to_corpus"] is False
    assert body["refresh_needed_count"] == 2
    assert body["note"] == NOTE_EN
    assert "registry_path" not in body
    assert not any(ch.isdigit() for ch in NOTE_EN)
    assert not any("\u4e00" <= ch <= "\u9fff" for ch in NOTE_EN)


def test_chinese_status_does_not_say_reviewed():
    body = public_refresh_status({}, english=False)
    assert body["note"] == NOTE_ZH
    assert "已审核" not in body["note"]
    assert body["written_to_corpus"] is False
