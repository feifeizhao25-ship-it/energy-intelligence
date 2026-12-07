"""报告缺项不补样例电价、涨幅或贷款比例。"""
from app.routers import reports as R


def test_missing_price_does_not_become_a_sample_tariff():
    metrics = R.calc_financial_metrics({"initial_investment": 1_000_000, "project_life_years": 25})
    assert metrics["metrics_source"] == "missing_input"
    assert metrics["irr"] is None
    assert metrics["npv"] is None
    assert metrics["cashflows"] == []


def test_assumption_table_leaves_blanks_blank():
    rows = dict(R.assumption_rows({}))
    assert rows["折现率"] == "未填写"
    assert rows["电价年涨幅"] == "未填写"
    assert rows["贷款比例"] == "未填写"
    assert rows["组件年衰减率"] == "未填写"
    assert rows["贷款期限"] == "未填写"
    filled = dict(R.assumption_rows({"loan_ratio": 0.7, "degradation_rate": 0.005}))
    assert filled["贷款比例"] == "70.0%"
    assert filled["组件年衰减率"] == "0.5%"


def test_demo_inputs_still_calculate():
    metrics = R.calc_financial_metrics(R._demo_data()["financial"])
    assert metrics["metrics_source"] == "report_formula"
    assert metrics["irr"] is not None
