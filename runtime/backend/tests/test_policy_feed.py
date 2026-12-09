"""The policy feed stays empty until a source is connected."""
from pathlib import Path

from app.services.policy_feed import POLICY_FEED_NOTE, policy_feed


def test_policy_feed_lists_nothing():
    body = policy_feed()
    assert body["connected"] is False
    assert body["items"] == []
    assert body["note"] == POLICY_FEED_NOTE
    assert not any(ch.isdigit() for ch in POLICY_FEED_NOTE)
    main = Path(__file__).resolve().parents[1].joinpath("app/main.py").read_text(encoding="utf-8")
    assert "v1_policies.router" in main
