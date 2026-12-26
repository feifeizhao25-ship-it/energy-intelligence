"""Structured pending candidates for provincial policy, TOU tariffs, consumption, GEC, and carbon market.

Candidates stay 待审核. They are not written into rag_sources.json, not retrieved as
published sources, and not used as formal conclusions. Reviewer names are never filled.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

CANDIDATES_PATH = Path(__file__).resolve().parents[2] / "data" / "rag_candidates_pending.json"

CATEGORIES = (
    "provincial_policy",
    "tou_tariff",
    "consumption",
    "green_certificate",
    "carbon_market",
)

REQUIRED_FIELDS = (
    "candidate_id",
    "category",
    "region",
    "jurisdiction",
    "title",
    "issuer",
    "source_org",
    "content",
    "status",
    "review_status",
    "reviewer",
    "usable_for_conclusion",
    "lang",
)


class CandidateFormatError(ValueError):
    """A candidate record is missing required structure or is not marked 待审核."""


def validate_candidate(record: Dict) -> List[str]:
    problems: List[str] = []
    cid = str(record.get("candidate_id") or "<missing>")
    for field in REQUIRED_FIELDS:
        if field not in record:
            problems.append(f"{cid}: missing {field}")
    if record.get("category") not in CATEGORIES:
        problems.append(f"{cid}: category must be one of {CATEGORIES}")
    if record.get("status") != "待审核" or record.get("review_status") != "待审核":
        problems.append(f"{cid}: status and review_status must be 待审核")
    if record.get("reviewer"):
        problems.append(f"{cid}: reviewer must stay empty until a human signs")
    if record.get("usable_for_conclusion") is not False:
        problems.append(f"{cid}: usable_for_conclusion must be false while 待审核")
    if str(record.get("review_status") or "") in {"已审核", "reviewed", "approved"}:
        problems.append(f"{cid}: candidates must not be marked reviewed")
    url = str(record.get("source_url") or "")
    url_status = str(record.get("source_url_status") or "")
    if url and not (url.startswith("https://") or url.startswith("http://")):
        problems.append(f"{cid}: source_url must be http(s) when present")
    if not url and url_status != "待核实":
        problems.append(f"{cid}: empty source_url requires source_url_status 待核实")
    if record.get("category") == "tou_tariff" and record.get("tou_prices"):
        problems.append(f"{cid}: pending tariff candidates must not invent TOU price numbers")
    return problems


def load_pending_candidates(path: Optional[Path] = None) -> List[Dict]:
    payload = json.loads((path or CANDIDATES_PATH).read_text(encoding="utf-8"))
    records = payload["candidates"] if isinstance(payload, dict) else payload
    problems: List[str] = []
    seen = set()
    for record in records:
        problems.extend(validate_candidate(record))
        cid = record.get("candidate_id")
        if cid in seen:
            problems.append(f"{cid}: duplicate candidate_id")
        seen.add(cid)
    if problems:
        raise CandidateFormatError("; ".join(problems))
    return list(records)


def candidate_as_blocked_source(record: Dict) -> Dict:
    """Shape a candidate like a RAG row that retrieval must refuse."""
    return {
        "source_id": record["candidate_id"],
        "status": "待审核",
        "evidence_status": "pending",
        "title": record.get("title"),
        "content": record.get("content"),
        "lang": record.get("lang") or "cn",
    }
