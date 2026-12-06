"""能4：国内光伏有三套收益率，且不使用美国投资税收抵免。能14：收不回时回收期为空。"""
from app.utils.financial_utils import evaluate_power_project, first_payback_year


def _solar(**extra):
    body = dict(
        capacity_mw=10,
        capex_per_w=3.5,
        opex_per_kw_yr=70,
        electricity_price=320,
        itc_rate=0,
        capacity_factor=0.16,
        degradation_rate=0.005,
        debt_ratio=0.7,
        interest_rate=0.045,
        tax_rate=0.25,
        project_life=25,
        currency="CNY",
        discount_rate=0.08,
        depreciation_method="straight_line",
        depreciation_years=20,
        residual_rate=0.05,
        itc_basis_reduction=0,
        ptc_per_mwh=0,
        en=False,
        kind="solar",
    )
    body.update(extra)
    return evaluate_power_project(**body)


def test_cny_solar_splits_three_irrs_and_drops_us_itc():
    metrics = _solar()
    assert metrics["basis"]["itc_rate"] == 0
    assert metrics["project_irr_pretax"] != metrics["equity_irr"]
    assert metrics["project_irr_aftertax"] == metrics["irr"]
    text = "\n".join(metrics["assumptions"])
    assert "全投资税前" in text
    assert "资本金" in text
    assert "投资税收抵免" not in text
    assert "ITC" not in text


def test_payback_is_empty_when_the_project_never_recovers():
    assert first_payback_year([-100, 1, 1]) is None
