"""人民币光伏财务不套用美国投资抵免和默认所得税。容量系数 78 仍应被拒绝。"""
import pytest
from pydantic import ValidationError

from app.schemas.finance import SolarFinanceRequest


def _body(**extra):
    payload = dict(
        capacity_mw=100,
        capex_per_w=4.85,
        opex_per_kw_yr=28.75,
        electricity_price=0.35,
        electricity_price_unit="per_kwh",
        capacity_factor=1456.8 * 0.78 / 8760,
        currency="CNY",
    )
    payload.update(extra)
    return SolarFinanceRequest(**payload)


def test_cny_without_tax_does_not_use_the_us_default(monkeypatch):
    monkeypatch.delenv("FINANCE_CN_TAX_RATE", raising=False)
    body = _body()
    assert body.itc_rate == 0
    assert body.tax_rate == 0
    assert any("待拍板" in note for note in body.notes_for(False))


def test_cny_tax_comes_from_config_when_set(monkeypatch):
    monkeypatch.setenv("FINANCE_CN_TAX_RATE", "0.25")
    body = _body()
    assert body.tax_rate == 0.25
    assert not any("待拍板" in note for note in body.notes_for(False))


def test_explicit_tax_is_kept():
    body = _body(tax_rate=0.25)
    assert body.tax_rate == 0.25


def test_capacity_factor_sent_as_a_percent_is_rejected():
    with pytest.raises(ValidationError):
        _body(capacity_factor=78)


def test_usd_still_defaults_to_its_own_tax():
    body = SolarFinanceRequest(
        capacity_mw=10,
        capex_per_w=1.1,
        opex_per_kw_yr=17,
        electricity_price=45,
        capacity_factor=0.25,
        currency="USD",
    )
    assert body.tax_rate == 0.21
    assert body.itc_rate == 0.30
