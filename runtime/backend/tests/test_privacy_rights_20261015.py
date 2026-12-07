"""个人信息权利接口：已挂载、导出、删除（匿名化 + 订单留存）、同意默认关闭。"""
import uuid
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select

from app.main import app
from app.models.alert import AlertRule
from app.models.cashflow import CashflowProjection
from app.models.database import FinancialModel, Project
from app.models.invoice_request import InvoiceRequest
from app.models.payment_order import PaymentOrder
from app.models.product_usage import DatasetDownload, PolicyAlertSubscription
from app.models.report import Report
from app.models.user import User


def test_privacy_routes_mounted_and_broken_module_removed():
    paths = set(app.openapi()["paths"])
    assert {"/api/v1/privacy/export", "/api/v1/privacy/delete-account", "/api/v1/privacy/consent"} <= paths
    assert not (Path(__file__).resolve().parents[1] / "app" / "services" / "compliance_gdpr.py").exists()


@pytest.mark.asyncio
async def test_requires_auth(client):
    assert (await client.get("/api/v1/privacy/export")).status_code == 401


async def _user_id(db_session, headers):
    from app.core.security import decode_token
    return decode_token(headers["Authorization"].split()[1])


@pytest.mark.asyncio
async def test_export_then_delete(client, auth_headers, db_session):
    uid = await _user_id(db_session, auth_headers)
    db_session.add(Project(id=str(uuid.uuid4()), user_id=uid, name="隐私测试项目", technology="solar", capacity_mw=1.0))
    db_session.add(PaymentOrder(id=str(uuid.uuid4()), order_no=f"T{uuid.uuid4().hex[:12]}", user_id=uid,
                                plan="pro", billing_period="yearly", amount_cny=Decimal("1980.00"), status="paid"))
    await db_session.commit()

    r = await client.get("/api/v1/privacy/export", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["id"] == uid and body["user"]["phone"]
    assert [p["name"] for p in body["projects"]] == ["隐私测试项目"]
    assert body["payment_orders"][0]["amount_cny"] == "1980.00"
    assert "attachment" in r.headers["content-disposition"]

    assert (await client.post("/api/v1/privacy/delete-account", json={"confirm": "no"}, headers=auth_headers)).status_code == 400
    r = await client.post("/api/v1/privacy/delete-account", json={"confirm": "DELETE"}, headers=auth_headers)
    assert r.status_code == 200 and r.json()["deleted"] is True

    db_session.expire_all()
    user = (await db_session.execute(select(User).where(User.id == uid))).scalar_one()
    assert user.phone is None and user.email is None and user.name == "已注销用户"
    assert (await db_session.execute(select(Project).where(Project.user_id == uid))).scalars().all() == []
    assert len((await db_session.execute(select(PaymentOrder).where(PaymentOrder.user_id == uid))).scalars().all()) == 1
    # 注销后旧令牌立即失效（token_version 递增）
    assert (await client.get("/api/v1/privacy/export", headers=auth_headers)).status_code == 401
    assert (await client.get("/api/v1/privacy/consent", headers=auth_headers)).status_code == 401


@pytest.mark.asyncio
async def test_consent_defaults_off_and_updates(client, auth_headers):
    r = await client.get("/api/v1/privacy/consent", headers=auth_headers)
    assert r.json()["analytics"] is False and r.json()["marketing"] is False
    r = await client.put("/api/v1/privacy/consent", json={"analytics": True}, headers=auth_headers)
    assert r.status_code == 200
    r = await client.get("/api/v1/privacy/consent", headers=auth_headers)
    assert r.json()["analytics"] is True and r.json()["marketing"] is False


@pytest.mark.asyncio
async def test_refresh_token_revoked_after_deletion(client, db_session):
    from app.core.security import create_access_token, create_refresh_token
    from app.utils.security import get_password_hash
    uid = str(uuid.uuid4())
    db_session.add(User(id=uid, phone=f"137{uuid.uuid4().hex[:8]}", password_hash=get_password_hash("x"),
                        name="待注销", role="user", market="cn", subscription_plan="free"))
    await db_session.commit()
    headers = {"Authorization": f"Bearer {create_access_token(uid)}"}
    refresh = create_refresh_token(uid)
    assert (await client.post("/api/v1/auth/refresh", params={"refresh_token": refresh})).status_code == 200
    assert (await client.post("/api/v1/privacy/delete-account", json={"confirm": "DELETE"}, headers=headers)).status_code == 200
    assert (await client.post("/api/v1/auth/refresh", params={"refresh_token": refresh})).status_code == 401
    assert (await client.get("/api/v1/privacy/consent", headers=headers)).status_code == 401


@pytest.mark.asyncio
async def test_deletion_removes_personal_rows_and_keeps_the_order(client, auth_headers, db_session):
    uid = await _user_id(db_session, auth_headers)
    project_id = str(uuid.uuid4())
    db_session.add(Project(id=project_id, user_id=uid, name="待删项目", technology="solar", capacity_mw=1.0))
    db_session.add(FinancialModel(id=str(uuid.uuid4()), project_id=project_id, scenario_name="base"))
    db_session.add(CashflowProjection(id=str(uuid.uuid4()), project_id=project_id, scenario_name="base"))
    db_session.add(Report(id=str(uuid.uuid4()), project_id=project_id, user_id=uid, report_type="pdf", title="待删报告"))
    db_session.add(AlertRule(id=str(uuid.uuid4()), user_id=uid, name="告警", source_id="policy-1"))
    db_session.add(PolicyAlertSubscription(id=str(uuid.uuid4()), user_id=uid, province="江苏"))
    db_session.add(DatasetDownload(id=str(uuid.uuid4()), user_id=uid, dataset_id="ghi"))
    db_session.add(InvoiceRequest(id=str(uuid.uuid4()), user_id=uid, order_no="INV-1", title="某某公司", tax_no="91310000"))
    db_session.add(PaymentOrder(id=str(uuid.uuid4()), order_no=f"T{uuid.uuid4().hex[:12]}", user_id=uid,
                                plan="pro", billing_period="yearly", amount_cny=Decimal("1.00"), status="paid"))
    await db_session.commit()

    response = await client.post("/api/v1/privacy/delete-account", json={"confirm": "DELETE"}, headers=auth_headers)
    assert response.status_code == 200
    db_session.expire_all()
    assert (await db_session.execute(select(Report).where(Report.user_id == uid))).scalars().all() == []
    assert (await db_session.execute(select(FinancialModel).where(FinancialModel.project_id == project_id))).scalars().all() == []
    assert (await db_session.execute(select(CashflowProjection).where(CashflowProjection.project_id == project_id))).scalars().all() == []
    assert (await db_session.execute(select(Project).where(Project.user_id == uid))).scalars().all() == []
    assert (await db_session.execute(select(AlertRule).where(AlertRule.user_id == uid))).scalars().all() == []
    assert (await db_session.execute(select(PolicyAlertSubscription).where(PolicyAlertSubscription.user_id == uid))).scalars().all() == []
    assert (await db_session.execute(select(DatasetDownload).where(DatasetDownload.user_id == uid))).scalars().all() == []
    invoice = (await db_session.execute(select(InvoiceRequest).where(InvoiceRequest.user_id == uid))).scalar_one()
    assert invoice.title == "已注销用户" and invoice.tax_no is None and invoice.order_no == "INV-1"
    assert len((await db_session.execute(select(PaymentOrder).where(PaymentOrder.user_id == uid))).scalars().all()) == 1
