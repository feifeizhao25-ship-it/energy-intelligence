import base64
from urllib.parse import parse_qs, urlparse

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from sqlalchemy import select

from app.config import settings
from app.models.payment_order import PaymentOrder
from app.models.user import User
from app.services.alipay_service import _canonical, alipay_service


@pytest.fixture
def alipay_keys(monkeypatch):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    values = {
        "ALIPAY_APP_ID": "2026000000000001",
        "ALIPAY_SELLER_ID": "2088000000000001",
        "ALIPAY_PRIVATE_KEY": private_pem,
        "ALIPAY_PUBLIC_KEY": public_pem,
        "ALIPAY_NOTIFY_URL": "https://api.example.cn/api/v1/billing/domestic/alipay/notify",
        "ALIPAY_RETURN_URL": "https://example.cn/membership/result",
        "ALIPAY_SANDBOX": True,
        "ALIPAY_GATEWAY_URL": "https://openapi-sandbox.dl.alipaydev.com/gateway.do",
    }
    for name, value in values.items():
        monkeypatch.setattr(settings, name, value)
    return private_key


def _sign_callback(private_key, params):
    signature = private_key.sign(
        _canonical(params, callback=True).encode(), padding.PKCS1v15(), hashes.SHA256()
    )
    return base64.b64encode(signature).decode()


def test_page_pay_uses_canonical_price_and_valid_rsa2_signature(alipay_keys):
    amount = alipay_service.price_for("pro", "yearly")
    assert str(amount) == "1980.00"
    url = alipay_service.create_page_pay_url(
        order_no="ENE202609020001", plan="pro", billing_period="yearly", amount=amount
    )
    params = {key: values[0] for key, values in parse_qs(urlparse(url).query).items()}
    signature = base64.b64decode(params.pop("sign"))
    alipay_keys.public_key().verify(
        signature, _canonical(params).encode(), padding.PKCS1v15(), hashes.SHA256()
    )
    assert params["method"] == "alipay.trade.page.pay"
    assert '"total_amount":"1980.00"' in params["biz_content"]


def test_callback_signature_rejects_tampering(alipay_keys):
    params = {
        "app_id": settings.ALIPAY_APP_ID,
        "seller_id": settings.ALIPAY_SELLER_ID,
        "out_trade_no": "ENE202609020002",
        "trade_no": "2026090222001",
        "trade_status": "TRADE_SUCCESS",
        "total_amount": "3980.00",
        "sign_type": "RSA2",
    }
    params["sign"] = _sign_callback(alipay_keys, params)
    assert alipay_service.verify_callback(params)
    params["total_amount"] = "0.01"
    assert not alipay_service.verify_callback(params)


@pytest.mark.asyncio
async def test_verified_callback_activates_once(
    client, auth_headers, db_session, alipay_keys
):
    user = (await db_session.execute(select(User))).scalar_one()
    user.usage_quota = {"scheduled_downgrade": {"status": "scheduled"}, "used": 5}
    await db_session.commit()
    created = await client.post(
        "/api/v1/billing/domestic/alipay/create",
        json={"plan": "full", "billing_period": "yearly"},
        headers=auth_headers,
    )
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["amount_cny"] == "3980.00"
    params = {
        "app_id": settings.ALIPAY_APP_ID,
        "seller_id": settings.ALIPAY_SELLER_ID,
        "out_trade_no": body["order_no"],
        "trade_no": "20260902220000000001",
        "trade_status": "TRADE_SUCCESS",
        "total_amount": "3980.00",
        "sign_type": "RSA2",
    }
    params["sign"] = _sign_callback(alipay_keys, params)
    paid = await client.post("/api/v1/billing/domestic/alipay/notify", data=params)
    assert paid.status_code == 200
    assert paid.text == "success"
    repeated = await client.post("/api/v1/billing/domestic/alipay/notify", data=params)
    assert repeated.status_code == 200
    await db_session.rollback()
    order = (
        await db_session.execute(
            select(PaymentOrder).where(PaymentOrder.order_no == body["order_no"])
        )
    ).scalar_one()
    user = await db_session.get(User, order.user_id)
    await db_session.refresh(user)
    assert order.status == "paid"
    assert order.period_start is not None and order.period_end > order.period_start
    assert user.subscription_plan == "full"
    assert user.usage_quota["scheduled_downgrade"]["status"] == "cancelled"
    assert user.usage_quota["used"] == 5


@pytest.mark.asyncio
async def test_valid_signature_with_wrong_seller_is_rejected(
    client, alipay_keys
):
    params = {
        "app_id": settings.ALIPAY_APP_ID,
        "seller_id": "2088999999999999",
        "out_trade_no": "missing",
        "trade_no": "20260902220000000002",
        "trade_status": "TRADE_SUCCESS",
        "total_amount": "1980.00",
        "sign_type": "RSA2",
    }
    params["sign"] = _sign_callback(alipay_keys, params)
    response = await client.post("/api/v1/billing/domestic/alipay/notify", data=params)
    assert response.status_code == 400



@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["closed", "refunded", "refund_pending"])
async def test_callback_cannot_reactivate_nonpayable_order(client, auth_headers, db_session, alipay_keys, status):
    created = await client.post("/api/v1/billing/domestic/alipay/create", json={"plan": "full", "billing_period": "yearly"}, headers=auth_headers)
    order = (await db_session.execute(select(PaymentOrder).where(PaymentOrder.order_no == created.json()["order_no"]))).scalar_one()
    order.status = status
    await db_session.commit()
    params = {"app_id": settings.ALIPAY_APP_ID, "seller_id": settings.ALIPAY_SELLER_ID,
              "out_trade_no": order.order_no, "trade_no": "guarded-transaction", "trade_status": "TRADE_SUCCESS",
              "total_amount": "3980.00", "sign_type": "RSA2"}
    params["sign"] = _sign_callback(alipay_keys, params)
    response = await client.post("/api/v1/billing/domestic/alipay/notify", data=params)
    assert response.status_code == 409
    await db_session.refresh(order)
    assert order.status == status


@pytest.mark.asyncio
async def test_paid_yearly_renewals_accumulate_and_duplicate_receipt_does_not(client, auth_headers, db_session, alipay_keys):
    from datetime import datetime, timezone
    from app.api.v1.billing import subscription_period_end
    ends = []
    for index in range(2):
        created = await client.post("/api/v1/billing/domestic/alipay/create", json={"plan": "full", "billing_period": "yearly"}, headers=auth_headers)
        order_no = created.json()["order_no"]
        params = {"app_id": settings.ALIPAY_APP_ID, "seller_id": settings.ALIPAY_SELLER_ID,
                  "out_trade_no": order_no, "trade_no": f"renewal-{index}", "trade_status": "TRADE_SUCCESS",
                  "total_amount": "3980.00", "sign_type": "RSA2"}
        params["sign"] = _sign_callback(alipay_keys, params)
        assert (await client.post("/api/v1/billing/domestic/alipay/notify", data=params)).status_code == 200
        await db_session.rollback()
        order = (await db_session.execute(select(PaymentOrder).where(PaymentOrder.order_no == order_no))).scalar_one()
        user = await db_session.get(User, order.user_id)
        await db_session.refresh(user)
        ends.append(user.subscription_expires_at)
        assert ends[-1].replace(tzinfo=timezone.utc) > datetime.now(timezone.utc)
        assert (await client.post("/api/v1/billing/domestic/alipay/notify", data=params)).status_code == 200
        await db_session.refresh(user)
        assert user.subscription_expires_at == ends[-1]
    assert ends[1] == subscription_period_end(ends[0], "yearly")


@pytest.mark.asyncio
async def test_postgres_concurrent_renewals_preserve_both_periods(client, auth_headers, db_session, alipay_keys):
    import asyncio
    from datetime import datetime, timezone
    if db_session.bind.dialect.name != "postgresql":
        pytest.skip("requires real PostgreSQL row locks")
    requests = []
    user = None
    for index in range(2):
        created = await client.post("/api/v1/billing/domestic/alipay/create", json={"plan": "full", "billing_period": "yearly"}, headers=auth_headers)
        order = (await db_session.execute(select(PaymentOrder).where(PaymentOrder.order_no == created.json()["order_no"]))).scalar_one()
        user = await db_session.get(User, order.user_id)
        params = {"app_id": settings.ALIPAY_APP_ID, "seller_id": settings.ALIPAY_SELLER_ID,
                  "out_trade_no": order.order_no, "trade_no": f"concurrent-renewal-{index}", "trade_status": "TRADE_SUCCESS",
                  "total_amount": "3980.00", "sign_type": "RSA2"}
        params["sign"] = _sign_callback(alipay_keys, params)
        requests.append(params)
    user.subscription_plan = "full"
    user.subscription_expires_at = datetime(2030, 1, 15, tzinfo=timezone.utc)
    await db_session.commit()
    responses = await asyncio.gather(*(client.post("/api/v1/billing/domestic/alipay/notify", data=params) for params in requests))
    assert [response.status_code for response in responses] == [200, 200]
    await db_session.refresh(user)
    assert user.subscription_expires_at == datetime(2032, 1, 15, tzinfo=timezone.utc)


@pytest.mark.asyncio
async def test_monthly_sale_rejected_but_historical_receipt_supported(client, auth_headers, db_session, alipay_keys):
    from uuid import uuid4
    from datetime import datetime, timezone
    response = await client.post('/api/v1/billing/domestic/alipay/create',
        json={'plan': 'full', 'billing_period': 'monthly'}, headers=auth_headers)
    assert response.status_code == 200, response.text
    assert response.json()['amount_cny'] == '398.00'
    team_monthly = await client.post('/api/v1/billing/domestic/alipay/create',
        json={'plan': 'team', 'billing_period': 'monthly'}, headers=auth_headers)
    assert team_monthly.status_code == 400
    user = (await db_session.execute(select(User))).scalar_one()
    user.subscription_plan = 'full'
    user.subscription_expires_at = datetime(2030, 1, 15, tzinfo=timezone.utc)
    order = PaymentOrder(id=str(uuid4()), order_no='historical-monthly', user_id=user.id,
        plan='full', billing_period='monthly', amount_cny=580, status='pending', provider='alipay')
    db_session.add(order)
    await db_session.commit()
    params = {'app_id': settings.ALIPAY_APP_ID, 'seller_id': settings.ALIPAY_SELLER_ID,
        'out_trade_no': order.order_no, 'trade_no': 'historical-receipt', 'trade_status': 'TRADE_SUCCESS',
        'total_amount': '580.00', 'sign_type': 'RSA2'}
    params['sign'] = _sign_callback(alipay_keys, params)
    assert (await client.post('/api/v1/billing/domestic/alipay/notify', data=params)).status_code == 200
    await db_session.refresh(user)
    assert user.subscription_expires_at.replace(tzinfo=timezone.utc) == datetime(2030, 2, 15, tzinfo=timezone.utc)
