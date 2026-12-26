"""
Stripe payment integration service.

stripe 为可选依赖：库未安装或未配置 STRIPE_SECRET_KEY 时，
本模块可正常 import，调用方通过 stripe_configured() 判断可用性，
不可用时由 API 层返回 503（而非 import 崩溃或 500）。

Freemium（eq-freemium-spec）：只售卖 premium 档位。月付
Premium Monthly $12.99、年付 Premium Annual $99.99，订阅创建时带
7 天免费试用（trial_period_days=7）。旧档位（starter/pro/enterprise/team）
结账请求由计费路由返回 400；旧价格的 webhook 事件只记日志并忽略。
"""
from typing import Optional

from app.config import settings


class StripeNotConfigured(RuntimeError):
    """stripe 库缺失或密钥未配置。"""


def _import_stripe():
    """惰性导入 stripe；未安装时返回 None。"""
    try:
        import stripe
    except ImportError:
        return None
    return stripe


def stripe_configured() -> bool:
    """stripe 库可用且已配置密钥。"""
    return _import_stripe() is not None and bool(settings.STRIPE_SECRET_KEY)


def _require_stripe():
    stripe = _import_stripe()
    if stripe is None:
        raise StripeNotConfigured("stripe library is not installed")
    if not settings.STRIPE_SECRET_KEY:
        raise StripeNotConfigured("STRIPE_SECRET_KEY is not configured")
    stripe.api_key = settings.STRIPE_SECRET_KEY
    return stripe


# Freemium（eq-freemium-spec）：只售卖 premium。
# 新价格：Premium Monthly $12.99 / Premium Annual $99.99。
# 旧价格（暂勿归档）：webhook 事件只记日志并忽略，不改动用户权益。
LEGACY_PRICE_IDS = {
    "price_1UcMX1L71Elmqdy89yunlkgd",  # Starter $9
    "price_1UcMX2L71Elmqdy8m4Wtmbr9",  # Pro $149
    "price_1UpcWxL71Elmqdy8hVVnvtQA",  # Pro 年 $1490
    "price_1UcMX2L71Elmqdy8WGGFZ5CE",  # Team $399
    "price_1UpcWyL71Elmqdy8xTgKX4Zq",  # Team 年 $3990
}
LEGACY_PLAN_NAMES = {"starter", "pro", "enterprise", "team"}


def tier_for_price_id(price_id):
    """把 Stripe 价格 ID 映射为档位：'premium'、'legacy' 或 None。"""
    if not price_id:
        return None
    if price_id in (
        settings.STRIPE_PREMIUM_MONTHLY_PRICE_ID,
        settings.STRIPE_PREMIUM_ANNUAL_PRICE_ID,
    ):
        return "premium"
    if price_id in LEGACY_PRICE_IDS:
        return "legacy"
    return None


def get_premium_price_id(cycle):
    """按计费周期返回 premium 价格 ID（monthly/annual 及其别名）。"""
    normalized = (cycle or "monthly").strip().lower()
    if normalized in ("annual", "annually", "year", "yearly"):
        return settings.STRIPE_PREMIUM_ANNUAL_PRICE_ID
    return settings.STRIPE_PREMIUM_MONTHLY_PRICE_ID


class StripeService:
    async def create_checkout_session(
        self,
        user_id: str,
        plan: str,
        customer_id: Optional[str] = None,
        billing_cycle: str = "monthly",
    ):
        """创建 Stripe 结账会话，返回 {"url", "id"}。

        只售卖 premium（含 7 天免费试用）；旧档位抛 ValueError，
        由计费路由映射为 HTTP 400。
        """
        stripe = _require_stripe()
        normalized_plan = (plan or "premium").strip().lower()
        if normalized_plan != "premium":
            raise ValueError(
                f"Unsupported plan '{plan}': only 'premium' is available. "
                "Legacy plans (starter, pro, enterprise, team) are no longer supported."
            )
        price_id = get_premium_price_id(billing_cycle)
        if not price_id:
            raise StripeNotConfigured("Premium Stripe price is not configured")
        kwargs = {
            "payment_method_types": ["card"],
            "mode": "subscription",
            "subscription_data": {"trial_period_days": 7},
            "line_items": [{"price": price_id, "quantity": 1}],
            # config.py 未定义回调 URL 配置项，用 getattr 兜底避免 AttributeError
            "success_url": getattr(settings, "STRIPE_SUCCESS_URL", None)
            or "https://localhost/billing/success",
            "cancel_url": getattr(settings, "STRIPE_CANCEL_URL", None)
            or "https://localhost/billing/cancel",
            "metadata": {"user_id": user_id, "plan": "premium"},
        }
        if customer_id:
            kwargs["customer"] = customer_id
        session = stripe.checkout.Session.create(**kwargs)
        return {"url": session.url, "id": session.id}

    async def create_billing_portal(self, customer_id: str) -> str:
        """创建 Stripe 客户门户会话并返回 URL。"""
        stripe = _require_stripe()
        session = stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=getattr(settings, "STRIPE_PORTAL_RETURN_URL", None)
            or "https://localhost/billing",
        )
        return session.url

    def create_billing_portal_session(self, customer_id: str) -> str:
        """创建 Stripe 客户门户会话（同步旧接口，保留兼容）。"""
        stripe = _require_stripe()
        session = stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=getattr(settings, "STRIPE_PORTAL_RETURN_URL", None)
            or "https://localhost/billing",
        )
        return session.url

    async def list_invoices(self, customer_id: str):
        """列出某客户的发票（最新在前）。"""
        stripe = _require_stripe()
        invoices = stripe.Invoice.list(customer=customer_id, limit=20)
        result = []
        for inv in invoices.data:
            result.append(
                {
                    "id": inv.id,
                    "number": getattr(inv, "number", None),
                    "status": inv.status,
                    "amount_due": inv.amount_due,
                    "currency": inv.currency,
                    "created": inv.created,
                    "hosted_invoice_url": getattr(inv, "hosted_invoice_url", None),
                    "pdf_url": getattr(inv, "invoice_pdf", None),
                }
            )
        return result

    def verify_webhook_signature(self, payload: bytes, sig: str) -> dict:
        """验签并解析 Stripe webhook；验签失败抛 ValueError（API 层映射 400）。"""
        stripe = _require_stripe()
        try:
            event = stripe.Webhook.construct_event(
                payload, sig, settings.STRIPE_WEBHOOK_SECRET
            )
            return event
        except (ValueError, stripe.error.SignatureVerificationError) as e:
            raise ValueError(f"Webhook verification failed: {str(e)}")

    def verify_webhook(self, payload: bytes, sig: str) -> dict:
        """验签并解析 Stripe webhook（旧接口，保留兼容）。"""
        return self.verify_webhook_signature(payload, sig)


stripe_service = StripeService()
