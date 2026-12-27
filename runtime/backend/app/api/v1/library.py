"""资料库接口：条目（带展示规则的结论）、个性化「为你推荐」、关注/静音/总开关、来访与已读记录。仅登录用户。

国内版（User.market = cn）只返回中文条目，国际版（global）只返回英文条目，两边的文案、错误信息都不混用。
"""
from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

import os

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.library import admin_review
from app.library import service, store
from app.models.user import User
from app.services.review_queue import build_review_queue

router = APIRouter(prefix="/library")

NOT_FOUND = {"zh": "资料不存在或尚未上线", "en": "This item does not exist or is not published yet"}
BAD_TOPIC = {"zh": "未知的主题", "en": "Unknown topic"}
FORBIDDEN_REVIEW = {"zh": "没有权限查看未审核资料", "en": "You do not have permission to view unpublished items"}
PENDING_LABELS = {"待审核", "Pending review", "pending_review"}


class PrefsBody(BaseModel):
    enabled: Optional[bool] = None
    follow: List[str] = Field(default_factory=list)
    unfollow: List[str] = Field(default_factory=list)
    mute: List[str] = Field(default_factory=list)
    unmute: List[str] = Field(default_factory=list)


class ReviewAction(BaseModel):
    note: str = ""


def _ok(data):
    return {"code": 0, "message": "success", "data": data}


def _unpublished(entry: dict) -> bool:
    display = entry.get("display") or {}
    status = str(entry.get("review_status") or display.get("review_status") or "")
    return display.get("state") == "pending" or status in PENDING_LABELS


def _published_only(items: list[dict]) -> list[dict]:
    return [entry for entry in items if not _unpublished(entry)]


def _today(zone) -> date:
    return datetime.now(zone).date()


async def _ctx(db: AsyncSession, user_id: str, tz: Optional[str]):
    """用户、工作台偏好（角色/技术/目标/地区）、本地日期。工作台那边的取数逻辑原样复用。"""
    from app.api.v1 import workbench as wb

    user = await db.scalar(select(User).where(User.id == user_id))
    usage = dict(user.usage_quota or {})
    wb_prefs = dict(usage.get(wb.KEY) or {})
    zone = wb._tz(user, wb_prefs, tz)
    return user, usage, wb_prefs, zone, wb


async def _reviewer(db: AsyncSession, user_id: str) -> tuple[User, str]:
    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise HTTPException(status_code=401, detail="登录已失效，请重新登录")
    label = (user.name or "").strip() or user.id
    if not admin_review.reviewer_allowed(user.id, user.phone):
        raise HTTPException(status_code=404, detail="页面不存在或你没有访问权限")
    return user, label


async def _require_review_queue_access(db: AsyncSession, user_id: str) -> User:
    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise HTTPException(status_code=401, detail="登录已失效，请重新登录")
    if not admin_review.reviewer_allowed(user.id, user.phone):
        lang = store.LANG[store.edition_of(user.market)]
        raise HTTPException(status_code=403, detail=FORBIDDEN_REVIEW[lang])
    return user


def _internal_reviewer(token: str | None, reviewer_id: str | None, reviewer_phone: str | None) -> str:
    expected = os.environ.get("NENGJIAN_INTERNAL_TOKEN", "")
    if expected and token != expected:
        raise HTTPException(status_code=401, detail="未授权")
    if not expected and os.environ.get("ENVIRONMENT", "development") not in {"development", "test"}:
        raise HTTPException(status_code=401, detail="内部令牌未配置")
    actor = (reviewer_id or "").strip()
    if not admin_review.reviewer_allowed(actor, reviewer_phone):
        raise HTTPException(status_code=404, detail="页面不存在或你没有访问权限")
    return actor


@router.get("/internal/pending")
async def internal_pending(
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
    x_reviewer_id: str | None = Header(default=None, alias="X-Reviewer-Id"),
    x_reviewer_phone: str | None = Header(default=None, alias="X-Reviewer-Phone"),
):
    _internal_reviewer(x_internal_token, x_reviewer_id, x_reviewer_phone)
    items = admin_review.pending_items("cn")
    return _ok({"items": items, "count": len(items), "edition": "cn"})


@router.post("/internal/{entry_id}/approve")
async def internal_approve(
    entry_id: str,
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
    x_reviewer_id: str | None = Header(default=None, alias="X-Reviewer-Id"),
    x_reviewer_phone: str | None = Header(default=None, alias="X-Reviewer-Phone"),
):
    actor = _internal_reviewer(x_internal_token, x_reviewer_id, x_reviewer_phone)
    try:
        entry = admin_review.approve_entry("cn", entry_id, actor, actor_id=actor, actor_phone=x_reviewer_phone)
    except admin_review.AdminReviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _ok({"entry": entry})


@router.post("/internal/{entry_id}/reject")
async def internal_reject(
    entry_id: str,
    body: ReviewAction,
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
    x_reviewer_id: str | None = Header(default=None, alias="X-Reviewer-Id"),
    x_reviewer_phone: str | None = Header(default=None, alias="X-Reviewer-Phone"),
):
    actor = _internal_reviewer(x_internal_token, x_reviewer_id, x_reviewer_phone)
    try:
        entry = admin_review.reject_entry("cn", entry_id, actor, body.note, actor_id=actor, actor_phone=x_reviewer_phone)
    except admin_review.AdminReviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _ok({"entry": entry})


@router.get("/admin/pending")
async def admin_pending(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user, _ = await _reviewer(db, user_id)
    edition = store.edition_of(user.market)
    items = admin_review.pending_items(edition)
    return _ok({"items": items, "count": len(items), "edition": edition})


@router.post("/admin/{entry_id}/approve")
async def admin_approve(entry_id: str, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user, label = await _reviewer(db, user_id)
    edition = store.edition_of(user.market)
    try:
        entry = admin_review.approve_entry(edition, entry_id, label, actor_id=user.id, actor_phone=user.phone)
    except admin_review.AdminReviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _ok({"entry": entry})


@router.post("/admin/{entry_id}/reject")
async def admin_reject(entry_id: str, body: ReviewAction, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user, label = await _reviewer(db, user_id)
    edition = store.edition_of(user.market)
    try:
        entry = admin_review.reject_entry(edition, entry_id, label, body.note, actor_id=user.id, actor_phone=user.phone)
    except admin_review.AdminReviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _ok({"entry": entry})


@router.get("/review-queue")
async def review_queue(tz: Optional[str] = Query(None), user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    """只读复核队列：过期、待审核、缺第二来源。仅审核员可看；不提供自动审批或自动通过。"""
    await _require_review_queue_access(db, user_id)
    user, _, _, zone, _ = await _ctx(db, user_id, tz)
    edition = store.edition_of(user.market)
    lang = "en" if edition == "global" else "cn"
    payload = build_review_queue(today=_today(zone), lang=lang)
    payload["edition"] = edition
    return _ok(payload)


@router.get("/entries")
async def entries(tz: Optional[str] = Query(None), user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user, usage, _, zone, _ = await _ctx(db, user_id, tz)
    edition, today = store.edition_of(user.market), _today(zone)
    items = _published_only(store.annotated(edition, today, preview=False))
    hidden = store.annotated(edition, today, include_hidden=True, preview=False)
    withheld_pending = sum(
        1 for entry in hidden
        if entry["display"].get("state") == "pending" and not entry["display"].get("visible")
    )
    marks = service.visit_badges(usage, items)
    for e in items:
        if e["id"] in marks:
            e["badge"] = marks[e["id"]]
    notice = None
    if not items and withheld_pending:
        notice = (
            f"The international library has {withheld_pending} items awaiting review. "
            "They are not shown, so the visible count is 0. This is not an empty library."
            if edition == "global" else
            f"资料库有 {withheld_pending} 条待审核，列表里不显示，所以可见条数是 0。这不是库是空的。"
        )
    return _ok({
        "entries": items,
        "count": len(items),
        "withheld_pending": withheld_pending,
        "notice": notice,
        "edition": edition,
        "lang": store.LANG[edition],
        "generated_for": today.isoformat(),
        "preview_pending": False,
    })


@router.get("/entries/{entry_id}")
async def entry_detail(entry_id: str, tz: Optional[str] = Query(None), user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user, _, _, zone, _ = await _ctx(db, user_id, tz)
    edition = store.edition_of(user.market)
    e = store.find(edition, entry_id, _today(zone), preview=False)
    if not e or _unpublished(e):
        raise HTTPException(status_code=404, detail=NOT_FOUND[store.LANG[edition]])
    return _ok(e)


@router.get("/feed")
async def feed(tz: Optional[str] = Query(None), user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user, usage, wb_prefs, zone, wb = await _ctx(db, user_id, tz)
    today = _today(zone)
    facts = await wb._facts(db, user_id, zone)
    out, new_usage = service.build_feed(user_id, user.market, usage, wb._profile(user, wb_prefs, facts, zone), facts, today)
    out["items"] = _published_only(list(out.get("items") or []))
    if new_usage != usage:
        user.usage_quota = new_usage
        await db.commit()
    return _ok(out)


@router.get("/preferences")
async def get_prefs(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.id == user_id))
    return _ok(service.public_prefs(dict(user.usage_quota or {}), store.LANG[store.edition_of(user.market)]))


@router.put("/preferences")
async def put_prefs(body: PrefsBody, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.id == user_id))
    lang = store.LANG[store.edition_of(user.market)]
    try:
        usage = service.apply_prefs(dict(user.usage_quota or {}), enabled=body.enabled, follow=body.follow, unfollow=body.unfollow, mute=body.mute, unmute=body.unmute)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=BAD_TOPIC[lang]) from e
    user.usage_quota = usage
    await db.commit()
    return _ok(service.public_prefs(usage, lang))


@router.post("/visit")
async def visit(tz: Optional[str] = Query(None), user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user, usage, _, zone, _ = await _ctx(db, user_id, tz)
    user.usage_quota = service.record_visit(usage, _today(zone))
    await db.commit()
    return _ok({"ok": True})


@router.post("/opened/{entry_id}")
async def opened(entry_id: str, tz: Optional[str] = Query(None), user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user, usage, _, zone, _ = await _ctx(db, user_id, tz)
    edition, today = store.edition_of(user.market), _today(zone)
    found = store.find(edition, entry_id, today, preview=False)
    if not found or _unpublished(found):
        raise HTTPException(status_code=404, detail=NOT_FOUND[store.LANG[edition]])
    user.usage_quota = service.record_open(usage, entry_id, today)
    await db.commit()
    return _ok({"ok": True})
