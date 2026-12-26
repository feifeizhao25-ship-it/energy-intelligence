"""Stripe 账单路由。

stripe 为可选依赖（见 app.services.stripe_service）：库未安装或
STRIPE_SECRET_KEY 未配置时，checkout/portal/subscription/invoices 返回 503
而非 import 崩溃；webhook 验签失败返回 400。

Freemium（eq-freemium-spec）：只售卖 premium 档位。旧档位
（starter/pro/enterprise/team）结账请求返回 400；旧价格的 webhook 事件只记
日志并忽略，不改动用户权益。
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.models.user import User
from app.services.stripe_service import (
    LEGACY_PLAN_NAMES,
    StripeNotConfigured,
    _import_stripe,
    stripe_configured,
    stripe_service,
    tier_for_price_id,
)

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
