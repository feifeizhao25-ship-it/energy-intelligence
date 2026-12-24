"""国内版第二批 P1：选址初评、政策变更空态、可研初稿导出。"""
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document

from app.services.feasibility_export import DRAFT_DISCLAIMER, build_draft, render_docx, render_pdf
from app.services.policy_alerts import list_published_changes, matches_subscription
from app.services.policy_diff import public_clause_diff
from app.services.report_typst import render_feasibility_source
from app.services.site_assessment import DISCLAIMER, assess_site, tariff_reference


def test_site_assessment_uses_offline_sample_and_disclaimer():
    result = assess_site(39.9, 116.41, name="北京选点")
    assert result["disclaimer"] == DISCLAIMER
    assert result["location"]["lat"] == 39.9
    assert result["resource"]["survey"] is False
    assert "现场" in result["field_survey"]["message"]
    assert result["resource"]["updated_at"]
    assert result["resource"]["source"]
    beijing = result["grid_tariff"]
    assert beijing["status"] == "待审核/请手动输入" or beijing["message"] == "待审核/请手动输入"


def test_unverified_province_asks_for_manual_tariff():
    item = tariff_reference("上海")
    assert item["usable_as_default"] is False
    assert "待审核" in item["status"] or "待审核" in item["message"]
    jiangsu = tariff_reference("江苏")
    assert jiangsu["source_url"].startswith("http")
    assert jiangsu["effective_date"]
    assert jiangsu["usable_as_default"] is False


def test_policy_diff_requires_real_bodies():
    empty = public_clause_diff("", "第一条 新内容")
    assert empty["changed"] is False
    changed = public_clause_diff("第一条 旧。第二条 保留。", "第一条 新。第二条 保留。", source_url="https://example.gov.cn/a")
    assert changed["changed"] is True
    assert changed["source_url"].startswith("https://")


def test_no_policy_db_means_empty_changes(tmp_path, monkeypatch):
    monkeypatch.setenv("NENGJIAN_POLICY_DB", str(tmp_path / "missing.sqlite"))
    assert list_published_changes("江苏", "光伏") == []
    assert matches_subscription("江苏省光伏发电项目管理办法", "江苏", "光伏")
    assert not matches_subscription("浙江省风电建设通知", "江苏", "光伏")


def test_feasibility_draft_contains_required_sections():
    draft = build_draft({
        "name": "苏州屋顶光伏",
        "province": "江苏",
        "capacity": "100",
        "electricity_price": "0.65",
        "metrics": {"annual_generation": 120000, "payback": 8.2, "irr": 9.1, "lcoe": 0.32},
    })
    assert draft["disclaimer"] == DRAFT_DISCLAIMER
    assert draft["tariff"]["source_url"]
    docx = render_docx(draft)
    text = "\n".join(p.text for p in Document(BytesIO(docx)).paragraphs)
    assert "项目基本参数" in text
    assert "所用电价标准" in text
    assert "核心测算假设" in text
    assert "敏感性说明" in text
    assert DRAFT_DISCLAIMER in text
    assert "内部收益率" in text
    assert "IRR" not in text
    assert "LCOE" not in text
    pdf = render_pdf(draft)
    assert pdf.startswith(b"%PDF")
    source = render_feasibility_source(draft["title"], "正文")
    assert DRAFT_DISCLAIMER in source


@pytest.mark.asyncio
async def test_site_assessment_and_export_http(client, auth_headers):
    denied = await client.post("/api/v1/resource/site-assessment", json={"lat": 32.06, "lng": 118.79})
    assert denied.status_code == 401
    ok = await client.post(
        "/api/v1/resource/site-assessment",
        headers=auth_headers,
        json={"lat": 32.06, "lng": 118.79, "province": "江苏", "city": "南京"},
    )
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["disclaimer"] == DISCLAIMER
    assert body["location"]["province"] == "江苏"
    exported = await client.post(
        "/api/v1/exports/feasibility",
        headers=auth_headers,
        json={"format": "docx", "name": "南京光伏", "province": "江苏", "capacity": "50", "electricity_price": "0.6"},
    )
    assert exported.status_code == 200, exported.text
    assert exported.content[:2] == b"PK"
    alerts = await client.get("/api/v1/alerts", headers=auth_headers)
    assert alerts.status_code == 200
    assert alerts.json()["policy"]["changes"] == []
    assert "不会编造" in alerts.json()["policy"]["empty_message"]
