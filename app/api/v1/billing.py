"""Stripe 账单路由。

stripe 为可选依赖（见 app.services.stripe_service）：库未安装或
STRIPE_SECRET_KEY 未配置时，checkout/portal/subscription/invoices 返回 503
而非 import 崩溃；webhook 验签失败返回 400。
Freemium（eq-freemium-spec）：只售卖 premium 档位。旧档位
（starter/pro/enterprise/team）结账请求返回 400；旧价格的 webhook 事件只记
日志并忽略，不改动用户权益。
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.core.subscription import ENTITLEMENTS, PLAN_QUOTAS
from app.models.database import Project
from app.models.user import User
from app.services.stripe_service import (
    LEGACY_PLAN_NAMES,
    StripeNotConfigured,
    _import_stripe,
    stripe_configured,
    stripe_service,
    tier_for_price_id,
)
from app.utils.response import success

router = APIRouter(prefix="/billing")


class CheckoutRequest(BaseModel):
    plan: str = "premium"
    billing_cycle: Optional[str] = Field(default=None, pattern="^(monthly|annual)$")
    cycle: Optional[str] = Field(default=None, pattern="^(monthly|annual)$")


def _require_billing_ready() -> None:
    if not stripe_configured():
        raise HTTPException(status_code=503, detail="Billing service is not configured")


def _subscription_price_ids(sub: dict) -> list:
    """Extract Stripe price ids from a subscription object's line items."""
    items = (sub.get("items") or {}).get("data") or []
    price_ids = []
    for item in items:
        price_id = ((item or {}).get("price") or {}).get("id")
        if price_id:
            price_ids.append(price_id)
    return price_ids


async def _get_user_or_404(user_id: str, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def _usage_count(user: User, category: str, period_key: str) -> int:
    """读取 user.usage_quota 中指定类别、指定周期键的累计计数。"""
    quota = user.usage_quota or {}
    bucket = quota.get(category) or {}
    if not isinstance(bucket, dict):
        return 0
    try:
        return int(bucket.get(period_key) or 0)
    except (TypeError, ValueError):
        return 0


def _usage_ratio(used: int, limit: int) -> float:
    if not limit or limit <= 0:
        return 0.0
    return round(used / limit, 4)


def _warning_level(ratio: float) -> str:
    if ratio >= 1:
        return "exceeded"
    if ratio >= 0.8:
        return "warning"
    return "normal"


def _usage_item(category: str, used: int, limit: int, period: str) -> dict:
    ratio = _usage_ratio(used, limit)
    return {
        "category": category,
        "used": used,
        "limit": limit,
        "usage_ratio": ratio,
        "warning_level": _warning_level(ratio),
        "period": period,
    }


def _usage_resets(now: datetime) -> dict:
    day_reset = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    if now.month == 12:
        month_reset = now.replace(year=now.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        month_reset = now.replace(month=now.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)
    return {"day": day_reset.isoformat(), "month": month_reset.isoformat()}


@router.get("/usage")
async def get_usage(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """当前登录用户的套餐与用量（App Plan & usage 页）。

    计数取登录用户自己的记录：AI 调用取 usage_quota["ai_calls"]
    当日累计，报告导出取 usage_quota["report_exports"] 当月累计，
    项目数取该用户名下的 Project 记录数；限额取 PLAN_QUOTAS /
    ENTITLEMENTS 中当前套餐的档位，不改动定价。
    """
    user = await _get_user_or_404(user_id, db)
    plan = user.plan
    quotas = PLAN_QUOTAS.get(plan, PLAN_QUOTAS["free"])
    max_projects = ENTITLEMENTS.get(plan, ENTITLEMENTS["free"])["max_projects"]

    now = datetime.now(timezone.utc)
    today = now.date()
    ai_used = _usage_count(user, "ai_calls", f"daily_{today.isoformat()}")
    report_used = _usage_count(user, "report_exports", f"monthly_{today.strftime('%Y-%m')}")
    project_count = (
        await db.execute(
            select(func.count()).select_from(Project).where(Project.user_id == user.id)
        )
    ).scalar_one()

    try:
        from app.services.entitlements_registry import load_registry

        tier = load_registry().get_tier(plan)
        plan_features = list(tier.get("features", [])) if isinstance(tier, dict) else []
    except Exception:
        plan_features = []

    return success(
        {
            "plan": plan,
            "plan_name": plan,
            "plan_features": plan_features,
            "items": [
                _usage_item("ai_queries", ai_used, quotas["ai_queries_per_day"], "day"),
                _usage_item("report_exports", report_used, quotas["report_exports_per_month"], "month"),
                _usage_item("projects", project_count, max_projects, "total"),
            ],
            "resets": _usage_resets(now),
        }
    )


@router.post("/checkout/session")
async def create_checkout_session(
    req: CheckoutRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    _require_billing_ready()
    user = await _get_user_or_404(user_id, db)
    # Freemium: only "premium" is sold. Legacy plans are rejected with a
    # clear 400 instead of being silently mapped to another plan.
    plan = (req.plan or "premium").strip().lower()
    if plan != "premium":
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported plan '{req.plan}': only 'premium' is available. "
            "Legacy plans (starter, pro, enterprise, team) are no longer supported.",
        )
    try:
        session = await stripe_service.create_checkout_session(
            user_id=user.id,
            plan=plan,
            billing_cycle=req.cycle or req.billing_cycle or "monthly",
        )
    except StripeNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "checkout_url": session["url"],
        "session_id": session["id"],
    }


@router.post("/portal")
async def create_billing_portal(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    _require_billing_ready()
    user = await _get_user_or_404(user_id, db)
    if not user.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No Stripe customer linked to this user")
    url = await stripe_service.create_billing_portal(user.stripe_customer_id)
    return {"portal_url": url}


@router.get("/subscription")
async def get_subscription(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user_or_404(user_id, db)
    return {
        "plan": user.plan,
        "status": user.subscription_status or "none",
        "stripe_customer_id": user.stripe_customer_id,
    }


@router.get("/invoices")
async def list_invoices(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    _require_billing_ready()
    user = await _get_user_or_404(user_id, db)
    if not user.stripe_customer_id:
        return {"invoices": []}
    invoices = await stripe_service.list_invoices(user.stripe_customer_id)
    return {"invoices": invoices}


@router.post("/webhook")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")
    try:
        event = stripe_service.verify_webhook_signature(payload, sig_header)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid webhook signature: {exc}") from exc
    event_type = event.get("type")
    if event_type == "checkout.session.completed":
        session_obj = event["data"]["object"]
        customer_id = session_obj.get("customer")
        metadata = session_obj.get("metadata") or {}
        user_id = metadata.get("user_id")
        if user_id:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
        elif customer_id:
            result = await db.execute(select(User).where(User.stripe_customer_id == customer_id))
            user = result.scalar_one_or_none()
        else:
            user = None
        if user is not None:
            user.stripe_customer_id = customer_id or user.stripe_customer_id
            user.subscription_status = "active"
            user.subscription_plan = "premium"
            await db.commit()
        return {"received": True}
    if event_type == "customer.subscription.created":
        sub = event["data"]["object"]
        customer_id = sub.get("customer")
        metadata = sub.get("metadata") or {}
        user_id = metadata.get("user_id")
        # Freemium: new premium prices grant "premium"; legacy prices are
        # logged and ignored (no entitlement change).
        price_ids = _subscription_price_ids(sub)
        tiers = {tier_for_price_id(price_id) for price_id in price_ids}
        if "premium" in tiers:
            new_plan = "premium"
        elif "legacy" in tiers:
            print(f"[billing webhook] Ignoring legacy-price subscription.created: prices={price_ids}")
            return {"received": True}
        else:
            meta_plan = (metadata.get("plan") or "").strip().lower()
            if meta_plan == "premium":
                new_plan = "premium"
            elif meta_plan in LEGACY_PLAN_NAMES:
                print(f"[billing webhook] Ignoring legacy-plan subscription.created: plan={meta_plan}")
                return {"received": True}
            else:
                print(f"[billing webhook] Ignoring subscription.created with unknown price/plan: prices={price_ids} plan={meta_plan!r}")
                return {"received": True}
        if user_id:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
        elif customer_id:
            result = await db.execute(select(User).where(User.stripe_customer_id == customer_id))
            user = result.scalar_one_or_none()
        else:
            user = None
        if user is not None:
            user.subscription_plan = new_plan
            user.subscription_status = sub.get("status") or "active"
            await db.commit()
        return {"received": True}
    if event_type in ("customer.subscription.updated", "customer.subscription.deleted"):
        sub = event["data"]["object"]
        customer_id = sub.get("customer")
        metadata = sub.get("metadata") or {}
        user_id = metadata.get("user_id")
        if user_id:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
        elif customer_id:
            result = await db.execute(select(User).where(User.stripe_customer_id == customer_id))
            user = result.scalar_one_or_none()
        else:
            user = None
        if user is None:
            return {"received": True}
        if event_type == "customer.subscription.deleted":
            user.subscription_status = "canceled"
            user.subscription_plan = "free"
        else:
            user.subscription_status = sub.get("status") or user.subscription_status
            price_ids = _subscription_price_ids(sub)
            tiers = {tier_for_price_id(price_id) for price_id in price_ids}
            if "premium" in tiers:
                user.subscription_plan = "premium"
            elif "legacy" in tiers:
                print(f"[billing webhook] Ignoring legacy-price subscription.updated: prices={price_ids}")
            else:
                meta_plan = (metadata.get("plan") or "").strip().lower()
                if meta_plan == "premium":
                    user.subscription_plan = "premium"
                elif meta_plan in LEGACY_PLAN_NAMES:
                    print(f"[billing webhook] Ignoring legacy-plan subscription.updated: plan={meta_plan}")
        await db.commit()
        return {"received": True}
    return {"received": True}
