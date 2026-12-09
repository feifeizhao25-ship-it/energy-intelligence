"""The EnergyIQ market pack stays English and does not carry prices."""

import json
from pathlib import Path

from app.services.market_pack_public import NOTE, load_market_pack, public_market_pack

ROOT = Path(__file__).resolve().parents[1]


def test_checked_in_pack_has_no_prices_or_legal_text():
    status = public_market_pack(load_market_pack())
    encoded = json.dumps(status)
    assert status["connected"] is True
    assert status["language"] == "en"
    assert status["cookie_banner_enabled"] is False
    assert status["prices_included"] is False
    assert status["legal_text_included"] is False
    assert status["note"] == NOTE
    assert "verified" not in status["note"].lower()
    for banned in ("0.4", "USD", "tariff", "1980"):
        assert banned not in encoded


def test_missing_pack_lists_nothing():
    missing = public_market_pack(load_market_pack(Path("/tmp/missing-market-pack.json")))
    assert missing["connected"] is False
    assert missing["prices_included"] is False
    assert missing["ai_notice"] is None


def test_route_is_mounted():
    text = (ROOT / "app/main.py").read_text(encoding="utf-8")
    assert "market_pack" in text
