"""管理端资料库审核：列出待审核、批准发布、退回。名单为空时无人能审。"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from app.library_live import review
from app.self_improve.approval import reviewers_from_env

from . import releases, store

LABELS = {"cn": {"review": ("已审核", "待审核"), "reject": "已退回"}, "global": {"review": ("Reviewed", "Pending review"), "reject": "Rejected"}}


class AdminReviewError(ValueError):
    pass


def _rejected_path(edition: str) -> Path:
    return store.data_dir() / f"rejected_entries_{edition}.json"


def load_rejected(edition: str) -> set[str]:
    path = _rejected_path(edition)
    if not path.exists():
        return set()
    data = json.loads(path.read_text("utf-8"))
    return {str(x) for x in data.get("ids", [])}


def save_rejected(edition: str, ids: set[str]) -> None:
    path = _rejected_path(edition)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"ids": sorted(ids)}, ensure_ascii=False, indent=2), "utf-8")


def reviewer_allowed(reviewer: str, extra: str | None = None) -> bool:
    allowed = reviewers_from_env()
    if not allowed:
        return False
    names = {reviewer.strip()} if reviewer else set()
    if extra:
        names.add(extra.strip())
    return bool(names & set(allowed))


def pending_items(edition: str) -> list[dict]:
    rejected = load_rejected(edition)
    pending_label = LABELS[edition]["review"][1]
    items = []
    for entry in store.load_document(edition)["entries"]:
        if entry.get("review_status") == pending_label and entry["id"] not in rejected:
            items.append({**entry, "origin": "document"})
    in_document = {entry["id"] for entry in store.load_document(edition)["entries"]}
    for entry in store.load_staged(edition):
        if entry["id"] in in_document or entry["id"] in rejected:
            continue
        items.append({**entry, "origin": "staged", "review_status": pending_label})
    return items


def _persist(edition: str, doc: dict, state: dict, action: str, entry_id: str, reviewer: str, note: str, baseline: dict) -> None:
    data = store.data_dir()
    data.mkdir(parents=True, exist_ok=True)
    rel_dir = data / "releases" / edition
    if not releases.list_releases(rel_dir):
        releases.record(rel_dir, baseline, action="baseline", entry_id="-", reviewer=reviewer, note="第一次审核动作前的工作文档")
    (data / f"reference_entries_{edition}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), "utf-8")
    store.state_path(edition).write_text(json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
    releases.record(rel_dir, doc, action=action, entry_id=entry_id, reviewer=reviewer, note=note)
    review._log(data / "library_review_log.jsonl", {"at": date.today().isoformat(), "action": action, "id": entry_id, "reviewer": reviewer, "note": note})


def approve_entry(edition: str, entry_id: str, reviewer: str, today: date | None = None, *, actor_id: str = "", actor_phone: str | None = None) -> dict:
    if not reviewer_allowed(actor_id or reviewer, actor_phone):
        raise AdminReviewError("当前账号不在审核名单中，或审核名单尚未配置。")
    today = today or date.today()
    labels = LABELS[edition]
    baseline = store.load_document(edition)
    doc = json.loads(json.dumps(baseline))
    state = store.load_state(edition)
    found = next((e for e in doc["entries"] if e["id"] == entry_id), None)
    if found is None:
        staged = next((e for e in store.load_staged(edition) if e["id"] == entry_id), None)
        if staged is None:
            raise AdminReviewError("没有这条待审核资料。")
        doc["entries"].append({**staged, "review_status": labels["review"][1]})
    try:
        approved = review.approve(
            doc,
            state,
            entry_id,
            reviewer,
            today,
            review_labels=labels["review"],
            snapshots_dir=store.data_dir() / "snapshots" / edition,
            log_path=store.data_dir() / "library_review_log.jsonl",
        )
    except review.ReviewError as exc:
        raise AdminReviewError(str(exc)) from exc
    rejected = load_rejected(edition)
    rejected.discard(entry_id)
    save_rejected(edition, rejected)
    _persist(edition, doc, state, "approve", entry_id, reviewer, "", baseline)
    return approved


def reject_entry(edition: str, entry_id: str, reviewer: str, note: str = "", *, actor_id: str = "", actor_phone: str | None = None) -> dict:
    if not reviewer_allowed(actor_id or reviewer, actor_phone):
        raise AdminReviewError("当前账号不在审核名单中，或审核名单尚未配置。")
    labels = LABELS[edition]
    baseline = store.load_document(edition)
    doc = json.loads(json.dumps(baseline))
    found = next((e for e in doc["entries"] if e["id"] == entry_id), None)
    staged = next((e for e in store.load_staged(edition) if e["id"] == entry_id), None)
    if found is None and staged is None:
        raise AdminReviewError("没有这条待审核资料。")
    if found is not None:
        found["review_status"] = labels["reject"]
        found["reject_note"] = (note or "").strip()
        found["reviewer"] = reviewer
        state = store.load_state(edition)
        _persist(edition, doc, state, "reject", entry_id, reviewer, note, baseline)
    rejected = load_rejected(edition)
    rejected.add(entry_id)
    save_rejected(edition, rejected)
    target = found or staged or {}
    return {**target, "review_status": labels["reject"], "id": entry_id}
