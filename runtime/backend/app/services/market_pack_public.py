"""Public EnergyIQ market pack. The file lists no prices and no legal text."""

from __future__ import annotations

import json
import re
from pathlib import Path

_CJK = re.compile(r"[\u3400-\u9fff]")
_PRICE_KEYS = {"price", "prices", "tariff", "tariffs", "amount", "lcoe", "rate"}
_LEGAL_KEYS = {"terms", "privacy", "legal", "legal_text"}
NOTE = (
    "The market pack is a static English file. "
    "It lists no price and no legal text. "
    "The cookie banner stays off unless the pack and the operator both enable it."
)
UNCONNECTED = "No market pack is connected. No price and no legal text are listed."


def load_market_pack(path: Path | None = None) -> dict | None:
    target = path or Path(__file__).resolve().parents[3] / "web-int" / "market-pack.json"
    try:
        loaded = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return loaded if isinstance(loaded, dict) else None


def public_market_pack(raw: dict | None) -> dict:
    if not isinstance(raw, dict) or raw.get("id") != "intl":
        return {
            "connected": False,
            "language": None,
            "cookie_banner_enabled": False,
            "prices_included": False,
            "legal_text_included": False,
            "ai_notice": None,
            "note": UNCONNECTED,
        }
    notice = raw.get("ai_notice")
    if not isinstance(notice, str) or _CJK.search(notice):
        notice = None
    return {
        "connected": True,
        "language": "en" if raw.get("default_language") == "en" else None,
        "cookie_banner_enabled": raw.get("cookie_banner_enabled") is True,
        "prices_included": any(key in raw for key in _PRICE_KEYS),
        "legal_text_included": any(key in raw for key in _LEGAL_KEYS),
        "ai_notice": notice,
        "note": NOTE,
    }
