"""Read-only review queue for library and RAG records.

Lists overdue, pending-review, and single-source items so a human can forward
them for professional re-check. This module never writes last_verified_at,
never marks a record 已审核, and never fills a reviewer name.
"""
from __future__ import annotations

from datetime import date
from typing import Dict, List, Optional

from app.library import store
from app.services.rag_candidates import load_pending_candidates
from app.services.rag_sources import SourceRegistry, verification_status

PENDING_EVIDENCE = {"pending", "quarantined", "invalid"}
PENDING_STATUS = {"待核实", "待审核"}
PENDING_REVIEW = {"待审核", "Pending review"}


def _reasons_for_source(source: Dict, registry: SourceRegistry, today: date) -> List[str]:
    reasons: List[str] = []
    if registry.freshness_of(source, today=today) == "stale":
        reasons.append("overdue")
    evidence = str(source.get("evidence_status") or "")
    status = str(source.get("status") or "")
    if evidence in PENDING_EVIDENCE or status in PENDING_STATUS:
        reasons.append("pending_review")
    if verification_status(source, registry) != "verified":
        reasons.append("missing_second_source")
    return reasons


def _source_row(source: Dict, registry: SourceRegistry, today: date, reasons: List[str]) -> Dict:
    verified = str(source.get("last_verified_at") or "")
    freshness = registry.freshness_of(source, today=today)
    label = None
    if freshness == "stale":
        label = f"待复核 · 上次核验 {verified or '日期未记录'}"
    return {
        "kind": "rag_source",
        "id": source.get("source_id"),
        "title": source.get("title"),
        "lang": source.get("lang"),
        "type": source.get("type"),
        "jurisdiction": source.get("jurisdiction"),
        "status": source.get("status"),
        "evidence_status": source.get("evidence_status"),
        "last_verified_at": verified or None,
        "verify_interval_days": source.get("verify_interval_days"),
        "freshness_status": freshness,
        "review_label": label,
        "source_url": source.get("source_url"),
        "corroborated_by": list(source.get("corroborated_by") or []),
        "reasons": reasons,
        "usable_for_conclusion": freshness != "stale" and "pending_review" not in reasons,
        "reviewer": "",
        "auto_approved": False,
    }


def _library_rows(today: date) -> List[Dict]:
    rows: List[Dict] = []
    for edition in store.EDITIONS:
        lang = store.LANG[edition]
        hidden = store.annotated(edition, today, include_hidden=True)
        for entry in hidden:
            display = entry.get("display") or {}
            review_status = str(entry.get("review_status") or display.get("review_status") or "")
            pending = review_status in PENDING_REVIEW or display.get("state") == "pending"
            if not pending:
                continue
            rows.append({
                "kind": "library_entry",
                "id": entry.get("id"),
                "title": entry.get("title"),
                "lang": lang,
                "edition": edition,
                "status": entry.get("status"),
                "review_status": review_status or "待审核",
                "reasons": ["pending_review"],
                "usable_for_conclusion": False,
                "reviewer": "",
                "auto_approved": False,
            })
        for entry in store.load_staged(edition):
            rows.append({
                "kind": "library_staged",
                "id": entry.get("id"),
                "title": entry.get("title"),
                "lang": lang,
                "edition": edition,
                "status": entry.get("status"),
                "review_status": entry.get("review_status") or "待审核",
                "reasons": ["pending_review"],
                "usable_for_conclusion": False,
                "reviewer": "",
                "auto_approved": False,
            })
    return rows


def _candidate_rows() -> List[Dict]:
    rows = []
    for item in load_pending_candidates():
        rows.append({
            "kind": "rag_candidate",
            "id": item.get("candidate_id"),
            "title": item.get("title"),
            "lang": item.get("lang") or "cn",
            "category": item.get("category"),
            "region": item.get("region"),
            "status": item.get("status"),
            "review_status": item.get("review_status"),
            "source_url": item.get("source_url"),
            "reasons": ["pending_review"] + (
                ["missing_second_source"] if not item.get("second_source_url") else []
            ),
            "usable_for_conclusion": False,
            "reviewer": "",
            "auto_approved": False,
        })
    return rows


def build_review_queue(
    *,
    today: Optional[date] = None,
    registry: Optional[SourceRegistry] = None,
    lang: Optional[str] = None,
) -> Dict:
    """Return the read-only queue. ``today`` defaults to the wall clock."""
    today = today or date.today()
    registry = registry or SourceRegistry.from_file()
    items: List[Dict] = []
    for source in registry.sources:
        if lang and source.get("lang") != lang:
            continue
        reasons = _reasons_for_source(source, registry, today)
        if reasons:
            items.append(_source_row(source, registry, today, reasons))
    items.extend(_library_rows(today))
    items.extend(_candidate_rows())
    if lang:
        items = [row for row in items if not row.get("lang") or row.get("lang") in {lang, "zh" if lang == "cn" else lang}]
    counts = {
        "overdue": sum(1 for row in items if "overdue" in row.get("reasons", [])),
        "pending_review": sum(1 for row in items if "pending_review" in row.get("reasons", [])),
        "missing_second_source": sum(1 for row in items if "missing_second_source" in row.get("reasons", [])),
        "total": len(items),
    }
    return {
        "generated_for": today.isoformat(),
        "read_only": True,
        "auto_approve": False,
        "reviewer_filled": False,
        "counts": counts,
        "items": items,
        "note": "只读复核队列。过期、待审核、缺第二来源的条目须人工对照原文复核。本接口不提供自动通过。",
    }


def overdue_alert(
    queue: Optional[Dict] = None,
    *,
    today: Optional[date] = None,
    count_threshold: int = 20,
    ratio_threshold: float = 0.25,
    registry: Optional[SourceRegistry] = None,
) -> Dict:
    """Summarise overdue RAG sources and whether the weekly check should alert."""
    today = today or date.today()
    registry = registry or SourceRegistry.from_file()
    sources = [source for source in registry.sources]
    stale = [source for source in sources if registry.freshness_of(source, today=today) == "stale"]
    total = len(sources) or 1
    ratio = len(stale) / total
    alert = len(stale) >= count_threshold or ratio >= ratio_threshold
    return {
        "generated_for": today.isoformat(),
        "total_sources": len(sources),
        "stale_count": len(stale),
        "stale_ratio": round(ratio, 4),
        "count_threshold": count_threshold,
        "ratio_threshold": ratio_threshold,
        "alert": alert,
        "stale_ids": [source.get("source_id") for source in stale],
        "message": (
            f"ALERT: {len(stale)}/{len(sources)} sources are past their review window "
            f"(count threshold {count_threshold}, ratio threshold {ratio_threshold})."
            if alert else
            f"OK: {len(stale)}/{len(sources)} sources are past their review window."
        ),
        "queue_total": None if queue is None else queue.get("counts", {}).get("total"),
    }
