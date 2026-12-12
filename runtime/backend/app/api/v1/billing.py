import os
import stripe
from datetime import datetime, timedelta, timezone
from calendar import monthrange
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.dependencies import get_current_user_id
from app.core.database import get_db
from app.models.user import User
from app.models.payment_order import PaymentOrder
from app.models.invoice_request import InvoiceRequest
from app.services.alipay_service import alipay_service
from app.services.alipay_reconcile import production_forbids_simulation, reconcile_orders
from app.services.wechat_pay_service import WechatPayError, place_order, query_order, refund_order, read_config, verify_notify, decrypt_resource
from app.services.stripe_service import stripe_service
from app.core.subscription import PLAN_QUOTAS
from app.services.billing_rules import renewal_quote, schedule_downgrade, refund_quote

stripe.api_key = settings.STRIPE_SECRET_KEY

router = APIRouter(prefix="/billing")

# ── 计费规则 (2026-10-18 定稿; 只测算/登记, 不接真实支付通道) ──────────────
class DowngradeRequest(BaseModel):
    plan: str

class RefundQuoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_no: str

@router.get("/rules")
async def get_billing_rules(request: Request):
    """公开计费规则: 年付唯一, 续费顺延, 降级下周期生效, 退款按未使用比例 (quote)。global 市场返回英文规则。"""
    from app.core.market import request_market
    if request_market(request) == "global":
        from app.services.market_localization import GLOBAL_BILLING_RULES
        return dict(GLOBAL_BILLING_RULES)
    return {"billing_period": "yearly", "renewal": "到期按年付续; 未到期从现到期日顺延1年, 已过期从付款日起算",
            "downgrade": "到期切换续费档位，周期内权益不变、不退差价；付费档位须续费后开通", "refund": "按本人已支付订单的实付金额和服务周期测算未使用天数，向下取整到分；本接口只出测算，实际退款由财务人工执行"}

@router.post("/renewal/quote")
async def post_renewal_quote(request: Request, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user: raise HTTPException(status_code=404, detail="用户不存在")
    from app.services.alipay_service import alipay_service
    try:
        # Effective entitlement becomes free after expiry; renewal uses the purchased tier.
        purchased_plan = user.subscription_plan or "free"
        from app.core.market import request_market
        market = request_market(request)
        price = None if market == "global" else alipay_service.price_for(purchased_plan, "yearly")
        return renewal_quote(current_plan=purchased_plan, current_expires_at=user.subscription_expires_at, now=datetime.now(timezone.utc), yearly_price_cny=price, market=market)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@router.post("/downgrade")
async def post_downgrade(payload: DowngradeRequest, request: Request, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.id == user_id)
        .with_for_update().execution_options(populate_existing=True))).scalar_one_or_none()
    if not user: raise HTTPException(status_code=404, detail="用户不存在")
    try:
        from app.core.market import request_market
        scheduled = schedule_downgrade(current_plan=user.plan, target_plan=payload.plan.lower(), current_expires_at=user.subscription_expires_at, now=datetime.now(timezone.utc), market=request_market(request))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    usage = dict(user.usage_quota or {}); usage["scheduled_downgrade"] = scheduled; user.usage_quota = usage
    await db.commit()
    return scheduled

@router.post("/refund/quote")
async def post_refund_quote(payload: RefundQuoteRequest, request: Request, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    order_no = payload.order_no.strip()
    if not order_no:
        raise HTTPException(status_code=400, detail="请提供已支付订单号")
    order = (await db.execute(
        select(PaymentOrder).where(PaymentOrder.order_no == order_no, PaymentOrder.user_id == user_id)
    )).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="找不到这笔订单")
    if order.status != "paid" or order.period_start is None or order.period_end is None:
        raise HTTPException(status_code=409, detail="这笔订单还不能自动测算退款，请财务按支付渠道记录人工核对")
    try:
        from app.core.market import request_market
        quote = refund_quote(
            paid_amount_cny=order.amount_cny,
            period_start=order.period_start,
            period_end=order.period_end,
            now=datetime.now(timezone.utc),
            market=request_market(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {**quote, "order_no": order.order_no}



def subscription_period_end(start: datetime, period: str) -> datetime:
    months = 12 if period == "yearly" else 1
    target = start.year * 12 + start.month - 1 + months
    year, month_zero = divmod(target, 12)
    month = month_zero + 1
    return start.replace(year=year, month=month, day=min(start.day, monthrange(year, month)[1]))


class AlipayCheckoutRequest(BaseModel):
    plan: str
    billing_period: Literal["monthly", "yearly"]


@router.get("/usage")
async def get_usage(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """返回会员权益的真实用量、剩余额度与 80%/95% 预警。"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    now = datetime.now(timezone.utc)
    usage = dict(user.usage_quota or {})
    from app.core.subscription import quotas_for_market
    from app.services.entitlements_registry import intl_registry_is_live

    en = (user.market or "cn") == "global"
    market = "global" if en else "cn"
    quota_table = quotas_for_market(market)
    limits = quota_table.get(user.plan, quota_table["free"])
    # 国内额度按北京时间零点换日。国际版仍用 UTC，避免把中国时区写进国际账号。
    from zoneinfo import ZoneInfo
    clock = now if en else now.astimezone(ZoneInfo("Asia/Shanghai"))

    def usage_item(category: str, used: int, limit: int, period: str):
        ratio = 0 if limit == -1 else used / max(limit, 1)
        level = "unlimited" if limit == -1 else "blocked" if ratio >= 1 else "critical" if ratio >= 0.95 else "warning" if ratio >= 0.8 else "normal"
        return {"category": category, "used": used, "limit": limit, "remaining": -1 if limit == -1 else max(limit - used, 0), "usage_ratio": round(ratio, 4), "warning_level": level, "period": period}

    day_key = f"daily_{clock.strftime('%Y-%m-%d')}"
    month_key = f"monthly_{clock.strftime('%Y-%m')}"
    from app.models.database import Project
    project_count = int(await db.scalar(select(func.count()).select_from(Project).where(Project.user_id == user_id)) or 0)
    tier = {}
    try:
        from app.services.entitlements_registry import load_registry
        tier = (load_registry().get("tiers") or {}).get(user.plan) or {}
    except Exception:
        tier = {}
    tomorrow = (clock + timedelta(days=1)).strftime("%Y-%m-%d")
    next_month = (clock.replace(day=1) + timedelta(days=32)).replace(day=1).strftime("%Y-%m-%d")
    return {
        "plan": user.plan,
        "plan_name": (tier.get("name_en") if en else tier.get("name")) or user.plan,
        "plan_features": [] if en and not intl_registry_is_live() else list(tier.get("features_en" if en else "features_zh") or []),
        "international_registry_enabled": intl_registry_is_live() if en else None,
        "international_registry_note": (
            "EnergyIQ tier names, prices, and quotas are not published. Checkout stays off."
            if en and not intl_registry_is_live() else None
        ),
        "items": [
            usage_item("ai_queries", int(dict(usage.get("ai_calls", {})).get(day_key, 0) or 0), limits["ai_queries_per_day"], "day"),
            usage_item("report_exports", int(dict(usage.get("report_exports", {})).get(month_key, 0) or 0), limits["report_exports_per_month"], "month"),
            usage_item("projects", project_count, limits.get("max_projects", -1), "total"),
        ],
        "resets": {"day": tomorrow, "month": next_month, "timezone": "UTC" if en else "Asia/Shanghai"},
    }


@router.post("/create-checkout")
async def create_checkout(
    plan: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Create Stripe checkout session for subscription."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if (user.market or "cn") == "cn":
        raise HTTPException(status_code=403, detail="国内版请使用国内支付渠道")
    customer_id = user.stripe_customer_id
    try:
        url = stripe_service.create_checkout_session(user_id, plan, customer_id)
        return {"url": url}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/domestic/alipay/create")
async def create_alipay_checkout(
    payload: AlipayCheckoutRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Create a server-priced, persistent Alipay page-pay order."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if (user.market or "cn") != "cn":
        raise HTTPException(status_code=400, detail="国际版用户请使用 Stripe 支付")
    try:
        amount = alipay_service.price_for(payload.plan, payload.billing_period)
        order_no = f"ENE{datetime.now(timezone.utc):%Y%m%d%H%M%S}{uuid4().hex[:12].upper()}"
        order = PaymentOrder(
            id=str(uuid4()),
            order_no=order_no,
            user_id=user_id,
            provider="alipay",
            plan=payload.plan,
            billing_period=payload.billing_period,
            amount_cny=amount,
            status="pending",
        )
        db.add(order)
        await db.flush()
        payment_url = alipay_service.create_page_pay_url(
            order_no=order_no,
            plan=payload.plan,
            billing_period=payload.billing_period,
            amount=amount,
        )
        await db.commit()
        return {
            "order_no": order_no,
            "amount_cny": f"{amount:.2f}",
            "payment_url": payment_url,
        }
    except (ValueError, RuntimeError) as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/domestic/alipay/notify", response_class=PlainTextResponse)
async def alipay_notify(request: Request, db: AsyncSession = Depends(get_db)):
    """Verify Alipay RSA2 notification and atomically activate membership."""
    form = await request.form()
    params = {str(key): str(value) for key, value in form.multi_items()}
    if params.get("simulate") == "1" or os.environ.get("PAYMENT_SIMULATION") == "1" and settings.ENVIRONMENT == "production":
        raise HTTPException(status_code=400, detail="不接受模拟到账")
    if not alipay_service.verify_callback(params):
        raise HTTPException(status_code=400, detail="支付宝回调验签失败")
    if params.get("trade_status") not in {"TRADE_SUCCESS", "TRADE_FINISHED"}:
        return "success"
    order_no = params.get("out_trade_no", "")
    trade_no = params.get("trade_no", "")
    try:
        paid_amount = Decimal(params.get("total_amount", "")).quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise HTTPException(status_code=400, detail="支付宝回调金额无效") from exc
    result = await db.execute(
        select(PaymentOrder)
        .where(PaymentOrder.order_no == order_no)
        .with_for_update()
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="支付订单不存在")
    if order.provider != "alipay" or paid_amount != order.amount_cny:
        raise HTTPException(status_code=400, detail="支付订单渠道或金额不匹配")
    if order.status == "paid":
        if order.provider_trade_no != trade_no:
            raise HTTPException(status_code=409, detail="支付流水号冲突")
        return "success"
    if order.status != "pending":
        raise HTTPException(status_code=409, detail="当前订单状态不允许开通会员")
    if order.billing_period not in {"monthly", "yearly"} or order.plan not in PLAN_QUOTAS or order.plan == "free":
        raise HTTPException(status_code=409, detail="订单套餐或账期无效，请核对")
    if not trade_no:
        raise HTTPException(status_code=400, detail="支付宝交易号缺失")
    duplicate = await db.execute(
        select(PaymentOrder.id).where(PaymentOrder.provider_trade_no == trade_no)
    )
    if duplicate.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="支付宝交易号已使用")
    user_result = await db.execute(
        select(User).where(User.id == order.user_id).with_for_update().execution_options(populate_existing=True)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="订单用户不存在")
    order.status = "paid"
    order.provider_trade_no = trade_no
    order.paid_at = datetime.now(timezone.utc)
    now = datetime.now(timezone.utc)
    previous_end = user.subscription_expires_at
    if previous_end is not None and previous_end.tzinfo is None:
        previous_end = previous_end.replace(tzinfo=timezone.utc)
    start = previous_end if user.subscription_plan == order.plan and previous_end and previous_end > now else now
    period_end = subscription_period_end(start, order.billing_period)
    user.subscription_expires_at = period_end
    order.period_start = start
    order.period_end = period_end
    user.subscription_plan = order.plan
    usage = dict(user.usage_quota or {})
    intent = usage.get("scheduled_downgrade")
    if isinstance(intent, dict) and intent.get("status") == "scheduled":
        usage["scheduled_downgrade"] = {**intent, "status": "cancelled",
            "reason": "新的付款已更新订阅", "processed_at": now.isoformat()}
        user.usage_quota = usage
    await db.commit()
    return "success"


@router.post("/webhook")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle Stripe webhook events and update user plan in DB."""
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        event = stripe_service.verify_webhook(payload, sig)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    event_object = event.get("data", {}).get("object", {})
    customer_id = event_object.get("customer", "")
    metadata = event_object.get("metadata", {}) or {}
    user_id_meta = metadata.get("user_id")
    user = await db.get(User, user_id_meta) if user_id_meta else None
    if not user and customer_id:
        result = await db.execute(select(User).where(User.stripe_customer_id == customer_id))
        user = result.scalar_one_or_none()
    if not user or (user.market or "cn") == "cn":
        return {"status": "ok"}

    if event["type"] == "customer.subscription.created":
        new_plan = metadata.get("plan")
        if new_plan not in {"pro", "enterprise"}:
            raise HTTPException(status_code=400, detail="订阅套餐信息无效")
        user.plan = new_plan
        if customer_id:
            user.stripe_customer_id = customer_id
    elif event["type"] == "customer.subscription.deleted":
        user.plan = "free"
    elif event["type"] == "checkout.session.completed":
        if customer_id:
            user.stripe_customer_id = customer_id
        plan = metadata.get("plan")
        if plan in {"pro", "enterprise"}:
            user.plan = plan

    await db.commit()

    return {"status": "ok"}


@router.get("/portal")
async def customer_portal(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Create Stripe billing portal session."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    if (user.market or "cn") == "cn":
        raise HTTPException(status_code=403, detail="国内版请在国内会员中心管理订单")
    if not user.stripe_customer_id:
        raise HTTPException(
            status_code=409,
            detail="尚无账单客户记录，请先完成支付再打开账单管理",
        )
    customer_id = user.stripe_customer_id
    try:
        url = stripe_service.create_billing_portal_session(customer_id)
        return {"url": url}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/subscription")
async def get_subscription(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get current subscription details from database."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    if (user.market or "cn") != "cn" and user.stripe_customer_id:
        try:
            subs = stripe.Subscription.list(customer=user.stripe_customer_id, limit=1)
            if subs.data:
                sub = subs.data[0]
                return {
                    "plan": user.plan,
                    "status": sub.status,
                    "current_period_end": sub.current_period_end,
                    "customer_id": user.stripe_customer_id,
                }
        except Exception:
            pass

    return {
        "plan": user.plan or "free",
        "status": "active",
        "current_period_end": user.subscription_expires_at.isoformat() if user.subscription_expires_at else None,
        "customer_id": None if (user.market or "cn") == "cn" else user.stripe_customer_id,
    }


@router.get("/invoices")
async def list_invoices(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get billing invoices from Stripe."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or (user.market or "cn") == "cn" or not user.stripe_customer_id:
        return {"invoices": []}

    try:
        invoices = stripe.Invoice.list(customer=user.stripe_customer_id, limit=20)
        return {
            "invoices": [
                {
                    "id": inv.id,
                    "amount_paid": inv.amount_paid / 100,
                    "currency": inv.currency,
                    "status": inv.status,
                    "created": inv.created,
                    "pdf": inv.invoice_pdf,
                }
                for inv in invoices.data
            ]
        }
    except Exception:
        return {"invoices": []}


class WechatCheckoutRequest(BaseModel):
    plan: str
    billing_period: Literal["monthly", "yearly"]
    trade_type: Literal["native", "jsapi"] = "native"
    openid: str | None = None


@router.post("/domestic/wechat/create")
async def create_wechat_checkout(
    payload: WechatCheckoutRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if (user.market or "cn") != "cn":
        raise HTTPException(status_code=400, detail="国际版用户请使用 Stripe 支付")
    try:
        production_forbids_simulation(settings.ENVIRONMENT, bool(settings.WECHAT_PAY_SANDBOX), os.environ.get("PAYMENT_SIMULATION"))
        amount = alipay_service.price_for(payload.plan, payload.billing_period)
        order_no = f"ENE{datetime.now(timezone.utc):%Y%m%d%H%M%S}{uuid4().hex[:12].upper()}"
        order = PaymentOrder(
            id=str(uuid4()), order_no=order_no, user_id=user_id, provider="wechat",
            plan=payload.plan, billing_period=payload.billing_period, amount_cny=amount, status="pending",
        )
        db.add(order)
        await db.flush()
        placed = await place_order(
            order_no=order_no, description=f"新能源智库-{payload.plan}-年付", amount_yuan=amount,
            trade_type=payload.trade_type, openid=payload.openid,
        )
        await db.commit()
        return {"order_no": order_no, "amount_cny": f"{amount:.2f}", "code_url": placed.get("code_url"), "prepay_id": placed.get("prepay_id")}
    except WechatPayError as exc:
        await db.rollback()
        status = 503 if exc.code == "WECHAT_PAY_NOT_CONFIGURED" else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    except (ValueError, RuntimeError) as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/domestic/wechat/notify")
async def wechat_notify(request: Request, db: AsyncSession = Depends(get_db)):
    raw = (await request.body()).decode()
    try:
        config = read_config()
    except WechatPayError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if config is None:
        raise HTTPException(status_code=503, detail="微信支付未配置")
    if not verify_notify(config, request.headers.get("wechatpay-timestamp", ""), request.headers.get("wechatpay-nonce", ""), raw, request.headers.get("wechatpay-signature", "")):
        raise HTTPException(status_code=400, detail="微信支付通知验签失败")
    try:
        body = __import__("json").loads(raw)
        resource = decrypt_resource(config["api_v3_key"], body["resource"])
    except Exception as exc:
        raise HTTPException(status_code=400, detail="微信支付通知无法解密") from exc
    if resource.get("trade_state") != "SUCCESS":
        return {"code": "SUCCESS", "message": "已忽略未成功的通知"}
    order_no = resource.get("out_trade_no", "")
    trade_no = resource.get("transaction_id", "")
    try:
        paid_amount = (Decimal(resource["amount"]["total"]) / Decimal(100)).quantize(Decimal("0.01"))
    except (InvalidOperation, KeyError, TypeError) as exc:
        raise HTTPException(status_code=400, detail="微信支付金额无效") from exc
    result = await db.execute(select(PaymentOrder).where(PaymentOrder.order_no == order_no).with_for_update())
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="支付订单不存在")
    if order.provider != "wechat" or paid_amount != order.amount_cny:
        raise HTTPException(status_code=400, detail="支付订单渠道或金额不匹配")
    if order.status == "paid":
        if order.provider_trade_no != trade_no:
            raise HTTPException(status_code=409, detail="支付流水号冲突")
        return {"code": "SUCCESS"}
    if order.status != "pending" or not trade_no:
        raise HTTPException(status_code=409, detail="当前订单状态不允许开通会员")
    if order.billing_period not in {"monthly", "yearly"} or order.plan not in PLAN_QUOTAS or order.plan == "free":
        raise HTTPException(status_code=409, detail="订单套餐或账期无效，请核对")
    duplicate = await db.execute(select(PaymentOrder.id).where(PaymentOrder.provider_trade_no == trade_no))
    if duplicate.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="微信交易号已使用")
    user_result = await db.execute(select(User).where(User.id == order.user_id).with_for_update())
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="订单用户不存在")
    order.status = "paid"
    order.provider_trade_no = trade_no
    order.paid_at = datetime.now(timezone.utc)
    now = datetime.now(timezone.utc)
    previous_end = user.subscription_expires_at
    if previous_end is not None and previous_end.tzinfo is None:
        previous_end = previous_end.replace(tzinfo=timezone.utc)
    start = previous_end if user.subscription_plan == order.plan and previous_end and previous_end > now else now
    order.period_start = start
    order.period_end = subscription_period_end(start, order.billing_period)
    user.subscription_expires_at = order.period_end
    user.subscription_plan = order.plan
    await db.commit()
    return {"code": "SUCCESS"}


@router.get("/domestic/wechat/query/{order_no}")
async def wechat_query(order_no: str, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    order = (await db.execute(select(PaymentOrder).where(PaymentOrder.order_no == order_no, PaymentOrder.user_id == user_id))).scalar_one_or_none()
    if not order or order.provider != "wechat":
        raise HTTPException(status_code=404, detail="支付订单不存在")
    try:
        return await query_order(order_no)
    except WechatPayError as exc:
        status = 503 if exc.code == "WECHAT_PAY_NOT_CONFIGURED" else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


class WechatRefundRequest(BaseModel):
    order_no: str


@router.post("/domestic/wechat/refund")
async def wechat_refund(payload: WechatRefundRequest, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    order = (await db.execute(select(PaymentOrder).where(PaymentOrder.order_no == payload.order_no, PaymentOrder.user_id == user_id))).scalar_one_or_none()
    if not order or order.provider != "wechat" or order.status != "paid":
        raise HTTPException(status_code=404, detail="没有可退款的微信订单")
    try:
        result = await refund_order(order_no=order.order_no, refund_no=f"R{uuid4().hex[:20]}", amount_yuan=order.amount_cny)
    except WechatPayError as exc:
        status = 503 if exc.code == "WECHAT_PAY_NOT_CONFIGURED" else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    if result.get("status") == "SUCCESS":
        order.status = "refunded"
        await db.commit()
    return {"status": result.get("status") or "PROCESSING", "invoice_no": None}


def _cron_authorized(request: Request) -> bool:
    secret = os.environ.get("CRON_SECRET", "")
    if not secret and settings.ENVIRONMENT != "production":
        secret = "dev-secret-key"
    return bool(secret) and request.headers.get("x-cron-secret") == secret


@router.post("/domestic/reconcile")
async def reconcile_payments(request: Request, db: AsyncSession = Depends(get_db)):
    if settings.ENVIRONMENT == "production" and os.environ.get("PAYMENT_SIMULATION") == "1":
        raise HTTPException(status_code=400, detail="生产环境禁止模拟支付")
    if not _cron_authorized(request):
        raise HTTPException(status_code=401, detail="无权执行对账")
    body = await request.json()
    bill = body.get("bill") if isinstance(body, dict) else None
    if not isinstance(bill, list):
        raise HTTPException(status_code=400, detail="请提供渠道账单")
    rows = (await db.execute(select(PaymentOrder).where(PaymentOrder.status == "paid"))).scalars().all()
    result = reconcile_orders(
        [{"order_no": row.order_no, "amount": row.amount_cny, "status": row.status} for row in rows],
        bill,
    )
    if result["alert"]:
        from ops.wecom import send_group_robot
        send_group_robot(f"支付对账差额 {result['diff']} 元，请人工核对。")
    from fastapi.responses import JSONResponse
    return JSONResponse(result, status_code=409 if result["alert"] else 200)


class InvoiceBody(BaseModel):
    order_no: str
    title: str
    tax_no: str | None = None


@router.post("/invoices/request", status_code=202)
async def request_invoice(payload: InvoiceBody, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    order = (await db.execute(select(PaymentOrder).where(PaymentOrder.order_no == payload.order_no, PaymentOrder.user_id == user_id))).scalar_one_or_none()
    if not order or order.status != "paid":
        raise HTTPException(status_code=404, detail="没有可开票的已支付订单")
    if not payload.title.strip():
        raise HTTPException(status_code=400, detail="请填写发票抬头")
    record = InvoiceRequest(
        id=str(uuid4()), user_id=user_id, order_no=order.order_no, title=payload.title.strip()[:200],
        tax_no=(payload.tax_no or "").strip()[:40] or None, status="pending_manual", invoice_no=None,
    )
    db.add(record)
    await db.commit()
    note = "已登记，待人工开票。未接入税控时不生成发票号。" if not os.environ.get("INVOICE_PROVIDER_KEY") else "已登记。税控回执到达前不生成发票号。"
    return {"id": record.id, "status": "pending_manual", "invoice_no": None, "note": note}
