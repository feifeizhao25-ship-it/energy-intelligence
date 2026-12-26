"""任务包 C：测算 Excel/PPT、敏感性、朗读隔离与备案占位。"""
from io import BytesIO
from zipfile import ZipFile
import uuid

import pytest

from app.core.security import create_access_token
from app.models.user import User
from app.utils.security import get_password_hash

SOLAR = {
    "capacity_mw": 10,
    "capex_per_w": 3.5,
    "opex_per_kw_yr": 60,
    "electricity_price": 0.4,
    "capacity_factor": 0.18,
    "currency": "CNY",
    "project_life": 25,
}


async def _headers(db_session, plan: str) -> dict:
    user = User(
        id=str(uuid.uuid4()),
        phone=f"139{uuid.uuid4().hex[:8]}",
        password_hash=get_password_hash("TestPass123!"),
        name="测算用户",
        role="user",
        market="cn",
        subscription_plan=plan,
        usage_quota={"ai_calls": {}, "report_exports": {}},
    )
    db_session.add(user)
    await db_session.commit()
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


def _xlsx_text(payload: bytes) -> str:
    with ZipFile(BytesIO(payload)) as archive:
        names = archive.namelist()
        assert "xl/workbook.xml" in names
        workbook = archive.read("xl/workbook.xml").decode("utf-8")
        sheets = [archive.read(name).decode("utf-8") for name in names if name.startswith("xl/worksheets/")]
    return workbook + "\n" + "\n".join(sheets)


@pytest.mark.asyncio
async def test_solar_finance_returns_monthly_generation(client, auth_headers):
    response = await client.post("/api/v1/finance/solar", headers=auth_headers, json=SOLAR)
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["monthly_generation_mwh"]) == 12
    assert abs(sum(body["monthly_generation_mwh"]) - body["annual_generation_mwh"]) < 0.01
    assert "现场逐月实测" in body["monthly_generation_note"]


@pytest.mark.asyncio
async def test_sensitivity_matches_finance_engine(client, auth_headers):
    base = await client.post("/api/v1/finance/solar", headers=auth_headers, json=SOLAR)
    sens = await client.post("/api/v1/finance/sensitivity", headers=auth_headers, json={"kind": "solar", **SOLAR})
    assert base.status_code == 200 and sens.status_code == 200, sens.text
    payload = sens.json()
    assert payload["source"] == "/api/v1/finance/solar"
    assert payload["base"]["irr"] == base.json()["irr"]
    factors = {row["factor"] for row in payload["scenarios"]}
    assert {"电价", "造价", "利用小时数"} <= factors
    price_down = next(row for row in payload["scenarios"] if row["factor"] == "电价" and row["change"] == "-10%")
    cheaper = await client.post("/api/v1/finance/solar", headers=auth_headers, json={**SOLAR, "electricity_price": 0.36})
    assert price_down["irr"] == cheaper.json()["irr"]


@pytest.mark.asyncio
async def test_office_export_requires_full_plan(client, db_session):
    headers = await _headers(db_session, "pro")
    denied = await client.post(
        "/api/v1/exports/office",
        headers=headers,
        json={"format": "xlsx", "kind": "solar", "name": "苏州光伏", "solar": SOLAR},
    )
    assert denied.status_code == 403


@pytest.mark.asyncio
async def test_excel_and_ppt_match_finance_and_keep_formula(client, db_session):
    headers = await _headers(db_session, "full")
    finance = await client.post("/api/v1/finance/solar", headers=headers, json=SOLAR)
    assert finance.status_code == 200, finance.text
    metrics = finance.json()
    xlsx = await client.post(
        "/api/v1/exports/office",
        headers=headers,
        json={"format": "xlsx", "kind": "solar", "name": "苏州光伏", "province": "江苏", "solar": SOLAR},
    )
    assert xlsx.status_code == 200, xlsx.text
    text = _xlsx_text(xlsx.content)
    assert "核心假设" in text and "逐月发电量" in text and "现金流与回收期" in text
    assert "SUM(B4:B15)" in text
    assert "AI 辅助生成，仅供前期测算参考" in text
    irr = metrics["irr"]
    if irr is not None:
        assert str(irr) in text
    monthly = metrics["monthly_generation_mwh"][0]
    assert str(monthly) in text
    pptx = await client.post(
        "/api/v1/exports/office",
        headers=headers,
        json={"format": "pptx", "kind": "solar", "name": "苏州光伏", "solar": SOLAR},
    )
    assert pptx.status_code == 200, pptx.text
    with ZipFile(BytesIO(pptx.content)) as archive:
        slides = "\n".join(archive.read(name).decode("utf-8") for name in archive.namelist() if name.startswith("ppt/slides/"))
    for chapter in ("项目概况", "资源与发电量", "财务指标与敏感性", "风险与待复核项"):
        assert chapter in slides
    assert "AI 辅助生成，仅供前期测算参考" in slides
    from app.services.bottom_line import find_violations

    assert find_violations(text, market="cn") == []
    assert find_violations(slides, market="cn") == []


@pytest.mark.asyncio
async def test_cn_tts_is_not_treated_as_speech(client):
    response = await client.post("/api/v1/fal/tts", json={"text": "测算结果仅供参考"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "unsupported"
    assert "正弦音" in body["error"]["message"]
    assert "audio_base64" not in body


@pytest.mark.asyncio
async def test_settings_show_unconfigured_filings(client, auth_headers, monkeypatch):
    monkeypatch.delenv("NENGJIAN_ICP_LICENSE", raising=False)
    monkeypatch.delenv("NENGJIAN_MODEL_FILING_NAME", raising=False)
    monkeypatch.delenv("NENGJIAN_MODEL_FILING_NO", raising=False)
    response = await client.get("/api/v1/settings", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["icp_license"] is None
    assert data["model_filing_name"] is None
    assert data["model_filing_no"] is None
