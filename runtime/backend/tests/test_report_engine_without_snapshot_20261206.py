"""智4：没有已保存的测算快照时，报告仍调用 evaluate_power_project。"""
from app.routers.reports import _demo_data, calc_financial_metrics


def test_demo_report_without_snapshot_uses_the_finance_engine():
    data = _demo_data()
    assert "finance_engine" not in data["financial"]
    metrics = calc_financial_metrics(data["financial"], capacity_mw=data["capacity_mw"])
    assert metrics["metrics_source"] == "finance_engine"
    assert metrics["project_irr_pretax"] != metrics["equity_irr"]
    assert metrics["irr"] == metrics["project_irr_aftertax"] / 100
    assert any("发电量现值" in line or "present value of generation" in line for line in metrics["assumptions"])
