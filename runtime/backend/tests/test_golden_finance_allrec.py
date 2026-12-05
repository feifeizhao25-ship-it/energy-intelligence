"""诊断报告 T-5.2b：测算类金标准回归框架（期望值留空，待审核人填写）。

- 算例在 tests/golden/finance_golden_cases.json，输入固定，expected 全部为 null。
- 一致性断言：同一输入下，计算接口、保存的模型、报告用的指标（calc_financial_metrics）的
  NPV / IRR / LCOE / 回收期必须一致。PDF 和网页都从报告指标取数，这里对齐到报告指标。
- 数值断言：只有审核人填了 expected（且写了 reviewer、reviewed_at）才比对；现在全部跳过。
"""
import json
import math
import uuid
from pathlib import Path

import pytest

from app.core.security import create_access_token
from app.models.user import User
from app.routers import reports as R
from app.utils.security import get_password_hash

CASES_FILE = Path(__file__).parent / "golden" / "finance_golden_cases.json"
METRICS = ("npv", "irr", "lcoe", "payback_years")


def _cases():
    return json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]


CASES = _cases() if CASES_FILE.exists() else []
IDS = [c["id"] for c in CASES]


def test_cases_file_present_and_well_formed():
    assert CASES_FILE.exists(), "金标准算例文件缺失"
    assert len(CASES) >= 3
    seen = set()
    for case in CASES:
        assert case["id"] not in seen
        seen.add(case["id"])
        assert case["kind"] in {"solar", "wind"}
        assert set(case["expected"]) == set(METRICS)
        filled = [k for k, v in case["expected"].items() if v is not None]
        for key in filled:
            assert isinstance(case["expected"][key], (int, float))
        # 没有审核人就不能有期望数字；有期望数字就必须写明审核人和日期。
        if filled:
            assert case.get("reviewer") and case.get("reviewed_at"), case["id"]
        else:
            assert case.get("status") == "待审核"


async def _user_headers(db_session):
    user = User(
        id=str(uuid.uuid4()), email=f"golden{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("TestPass123!"), name="Golden", role="user", market="global",
        subscription_plan="pro", usage_quota={"ai_calls": {}, "report_exports": {}},
    )
    db_session.add(user)
    await db_session.commit()
    return user.id, {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


async def _run_case(client, db_session, case):
    user_id, headers = await _user_headers(db_session)
    api = await client.post(f"/api/v1/finance/{case['kind']}", headers=headers, json=case["inputs"])
    assert api.status_code == 200, api.text
    api_body = api.json()
    api_body = api_body.get("data", api_body)
    project = await client.post("/api/v1/projects", headers=headers, json={
        "name": f"Golden {case['id']}", "technology": case["kind"], "capacity_kw": case["inputs"]["capacity_mw"] * 1000,
        "location": {"latitude": 33.4, "longitude": -112.0, "address": "Phoenix, Arizona"}})
    assert project.status_code == 201, project.text
    pid = project.json()["data"]["id"]
    saved = await client.post(f"/api/v1/finance/models/{pid}", headers=headers, json=case["inputs"])
    assert saved.status_code == 200, saved.text
    data = await R.fetch_project_data(db_session, pid, user_id)
    report = R.calc_financial_metrics(data["financial"])
    return api_body, data["financial"].get("stored_metrics") or {}, report


def _close(a, b, rel=1e-6, abs_=1e-6):
    if a is None or b is None:
        return a is None and b is None
    return math.isclose(float(a), float(b), rel_tol=rel, abs_tol=abs_)


@pytest.mark.asyncio
@pytest.mark.parametrize("case", CASES, ids=IDS)
async def test_api_saved_model_and_report_agree(client, db_session, case):
    api, stored, report = await _run_case(client, db_session, case)
    assert report["metrics_source"] == "finance_engine", "报告没有复用计算接口的结果"
    # 报告里的 IRR 是小数，接口里是百分数
    pairs = {
        "npv": (api["npv"], report["npv"]),
        "irr": (api["irr"], None if report["irr"] is None else report["irr"] * 100),
        "lcoe": (api["lcoe"], report["lcoe"]),
        "payback_years": (api["payback_years"], report["payback_years"]),
    }
    bad = {k: v for k, v in pairs.items() if not _close(*v, rel=1e-4, abs_=1e-3)}
    assert not bad, bad
    for key in ("npv", "lcoe"):
        if stored.get(key) is not None:
            assert _close(stored[key], api[key], rel=1e-4, abs_=0.01), (key, stored[key], api[key])


@pytest.mark.asyncio
@pytest.mark.parametrize("case", CASES, ids=IDS)
async def test_matches_reviewed_expected_values(client, db_session, case):
    expected = {k: v for k, v in case["expected"].items() if v is not None}
    if not expected:
        pytest.skip("期望值待审核人填写")
    api, _, _ = await _run_case(client, db_session, case)
    tol = case["tolerance"]
    if "npv" in expected:
        assert math.isclose(api["npv"], expected["npv"], rel_tol=tol["npv_rel"])
    if "irr" in expected:
        assert abs(api["irr"] - expected["irr"]) <= tol["irr_abs"]
    if "lcoe" in expected:
        assert math.isclose(api["lcoe"], expected["lcoe"], rel_tol=tol["lcoe_rel"])
    if "payback_years" in expected:
        assert abs(api["payback_years"] - expected["payback_years"]) <= tol["payback_abs"]
