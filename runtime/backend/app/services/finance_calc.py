"""Shared /finance engine used by the API, sensitivity and office export."""
from __future__ import annotations

from fastapi import HTTPException

from app.schemas.finance import StorageFinanceRequest, StorageFinanceResponse
from app.utils.financial_utils import calc_irr, calc_npv, evaluate_power_project

STORAGE_ASSUMPTION_VERSION = "storage-arbitrage-v1.1"


def storage_model(body: StorageFinanceRequest) -> dict:
    """Auditable storage-arbitrage maths from explicit assumptions only (shared by /storage and saved models).

    Net revenue is discharged energy times the peak price, minus charged energy times the off-peak price.
    Charged energy is discharged energy divided by round-trip efficiency, so a round trip buys more
    electricity than it sells. Payback is null when the project does not recover its cost within its life.
    """
    if body.peak_price_per_mwh <= body.offpeak_price_per_mwh:
        raise HTTPException(status_code=422, detail="峰时电价必须高于谷时电价")
    total_capex = body.capacity_mwh * 1000 * body.capex_per_kwh
    annual_opex = total_capex * body.annual_opex_rate
    price_spread = body.peak_price_per_mwh - body.offpeak_price_per_mwh
    initial_discharged = body.capacity_mwh * body.cycles_per_year * body.roundtrip_efficiency
    initial_charged = initial_discharged / body.roundtrip_efficiency
    cashflows = [-total_capex]
    discharged_energy = []
    charged_energy = []
    for year in range(body.project_life):
        retained_capacity = max(0.0, 1 - body.annual_degradation_rate * year)
        discharged = initial_discharged * retained_capacity
        charged = discharged / body.roundtrip_efficiency
        discharged_energy.append(discharged)
        charged_energy.append(charged)
        cashflows.append(discharged * body.peak_price_per_mwh - charged * body.offpeak_price_per_mwh - annual_opex)

    irr = calc_irr(cashflows)
    npv = calc_npv(body.discount_rate, cashflows)
    cumulative = -total_capex
    payback = None
    for year, cashflow in enumerate(cashflows[1:], start=1):
        previous = cumulative
        cumulative += cashflow
        if cumulative >= 0 and cashflow > 0:
            payback = (year - 1) + (-previous / cashflow)
            break
    discounted_costs = total_capex + sum(
        annual_opex / ((1 + body.discount_rate) ** year) for year in range(1, body.project_life + 1)
    )
    discounted_charging = sum(
        charged * body.offpeak_price_per_mwh / ((1 + body.discount_rate) ** year)
        for year, charged in enumerate(charged_energy, start=1)
    )
    discounted_energy = sum(
        energy / ((1 + body.discount_rate) ** year) for year, energy in enumerate(discharged_energy, start=1)
    )
    lcos_excluding = discounted_costs / discounted_energy if discounted_energy > 0 else 0
    lcos_including = (discounted_costs + discounted_charging) / discounted_energy if discounted_energy > 0 else 0
    return dict(
        total_capex=total_capex, annual_opex=annual_opex, price_spread=price_spread,
        initial_discharged=initial_discharged, initial_charged=initial_charged,
        cashflows=cashflows, irr=irr, npv=npv,
        payback=payback, lcos=lcos_excluding, lcos_excluding=lcos_excluding, lcos_including=lcos_including,
    )


def storage_response(body: StorageFinanceRequest, en: bool) -> StorageFinanceResponse:
    """Shared by the storage endpoint and the saved-model path."""
    m = storage_model(body)
    irr, npv, payback = m["irr"], m["npv"], m["payback"]
    net_revenue = m["initial_discharged"] * body.peak_price_per_mwh - m["initial_charged"] * body.offpeak_price_per_mwh
    formula = (
        "Net revenue = discharged MWh × peak price − charged MWh × off-peak price. "
        "Charged MWh = discharged MWh / round-trip efficiency."
        if en else
        "净收入 = 放电量 × 峰时电价 − 充电量 × 谷时电价。充电量 = 放电量 / 往返效率。"
    )
    not_counted = "not included" if en else "未计"
    lcos_note = (
        "lcos excludes charging electricity. lcos_including_charging_cost includes it."
        if en else
        "lcos 不含充电电费。lcos_including_charging_cost 含充电电费。"
    )
    return StorageFinanceResponse(
        irr=None if irr is None else round(float(irr), 4),
        npv=round(float(npv), 2),
        lcos=round(m["lcos_excluding"], 4),
        lcos_excluding_charging_cost=round(m["lcos_excluding"], 4),
        lcos_including_charging_cost=round(m["lcos_including"], 4),
        payback_years=None if payback is None else round(float(payback), 2),
        annual_revenue=round(net_revenue, 2),
        annual_discharged_mwh=round(m["initial_discharged"], 2),
        annual_charged_mwh=round(m["initial_charged"], 2),
        total_capex=round(m["total_capex"], 2),
        cashflows=[round(value, 2) for value in m["cashflows"][1:]],
        assumption_version=STORAGE_ASSUMPTION_VERSION,
        assumptions={
            "source": "user_input",
            "roundtrip_efficiency": body.roundtrip_efficiency,
            "annual_degradation_rate": body.annual_degradation_rate,
            "annual_opex_rate": body.annual_opex_rate,
            "discount_rate": body.discount_rate,
            "project_life": body.project_life,
            "currency": body.currency,
            "revenue_formula": formula,
            "tax": not_counted,
            "battery_replacement": not_counted,
            "lcos": lcos_note,
            "payback": "null when the cost is not recovered within the project life" if en else "寿命期内无法回收时为空",
        },
    )


def power_metrics(body, *, wind: bool, en: bool) -> dict:
    """Same engine for the solar and wind endpoints, comparison and saved models."""
    sent = set(getattr(body, "model_fields_set", set()))
    metrics = evaluate_power_project(
        capacity_mw=body.capacity_mw,
        capex_per_w=(body.capex_per_kw / 1000) if wind else body.capex_per_w,
        opex_per_kw_yr=body.opex_per_kw_yr,
        electricity_price=body.electricity_price,
        itc_rate=0 if wind else body.itc_rate,
        capacity_factor=body.wind_capacity_factor if wind else body.capacity_factor,
        degradation_rate=body.degradation_rate,
        debt_ratio=body.debt_ratio,
        interest_rate=body.interest_rate,
        tax_rate=body.tax_rate,
        project_life=body.project_life,
        currency=body.currency,
        discount_rate=body.discount_rate,
        depreciation_method=body.depreciation_method,
        depreciation_years=body.depreciation_years,
        residual_rate=body.residual_rate,
        itc_basis_reduction=None if wind else body.itc_basis_reduction,
        ptc_per_mwh=body.ptc_per_mwh if wind else 0.0,
        en=en,
        kind="wind" if wind else "solar",
        discount_rate_defaulted="discount_rate" not in sent,
    )
    metrics["input_notes"] = body.notes_for(en)
    return metrics
