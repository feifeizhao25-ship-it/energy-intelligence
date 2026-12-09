"""Public weekly reconciliation status. No score is written and no reviewer is recorded."""

from __future__ import annotations

import json
from pathlib import Path

NOTE_EN = "Weekly candidates stay pending review. No score is written. No reviewer is recorded."
NOTE_ZH = "周报候选保持待审核。没有写入分数。没有审核人。"


def load_weekly_manifest(path: Path | None = None) -> dict:
    target = path or Path(__file__).with_name("energy_weekly_sources.json")
    try:
        loaded = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def public_weekly_status(manifest: dict | None, english: bool = True) -> dict:
    body = manifest or {}
    sources = body.get("sources") if isinstance(body.get("sources"), list) else []
    conflicts = body.get("conflicts") if isinstance(body.get("conflicts"), list) else []
    unresolved = sum(
        1 for item in conflicts if isinstance(item, dict) and not item.get("resolution")
    )
    return {
        "review_status": "pending review" if english else "待审核",
        "reviewer": None,
        "source_count": len(sources),
        "unresolved_conflict_count": unresolved,
        "written_to_corpus": False,
        "note": NOTE_EN if english else NOTE_ZH,
    }
