from typing import Union

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.finance import SolarFinanceRequest, WindFinanceRequest, FinancialModelResponse
from app.utils.financial_utils import (
    calc_irr,
    calc_npv,
    calc_lcoe,
    build_solar_cashflows,
    build_wind_cashflows,
    annual_schedule,
    calc_dscr,
    calc_sensitivity,
)
from app.core.dependencies import get_current_user_id
from app.core.database import get_db

router = APIRouter(prefix="/finance")


def _solar_params(body) -> dict:
    """Request values as a plain dict, for rebuilds in sensitivity runs."""
    return {
        "capacity_mw": body.capacity_mw,
        "capex_per_w": body.capex_per_w,
        "opex_per_kw_yr": body.opex_per_kw_yr,
        "electricity_price": body.electricity_price,
        "itc_rate": body.itc_rate,
        "capacity_factor": body.capacity_factor,
        "degradation_rate": body.degradation_rate,
        "debt_ratio": body.debt_ratio,
        "interest_rate": body.interest_rate,
        "tax_rate": body.tax_rate,
        "project_life": body.project_life,
    }


def _wind_params(body) -> dict:
    """Request values as a plain dict, for rebuilds in sensitivity runs."""
    return {
        "capacity_mw": body.capacity_mw,
        "capex_per_kw": body.capex_per_kw,
        "opex_per_kw_yr": body.opex_per_kw_yr,
        "electricity_price": body.electricity_price,
        "capacity_factor": body.wind_capacity_factor,
        "degradation_rate": body.degradation_rate,
        "debt_ratio": body.debt_ratio,
        "interest_rate": body.interest_rate,
        "tax_rate": body.tax_rate,
        "project_life": body.project_life,
    }


def _solar_build(params: dict):
    return build_solar_cashflows(
        capacity_mw=params["capacity_mw"],
        capex_per_w=params["capex_per_w"],
        opex_per_kw_yr=params["opex_per_kw_yr"],
        electricity_price=params["electricity_price"],
        itc_rate=params["itc_rate"],
        capacity_factor=params["capacity_factor"],
        degradation_rate=params["degradation_rate"],
        debt_ratio=params["debt_ratio"],
        interest_rate=params["interest_rate"],
        tax_rate=params["tax_rate"],
        project_life=params["project_life"],
    )


def _wind_build(params: dict):
    return build_wind_cashflows(
        capacity_mw=params["capacity_mw"],
        capex_per_kw=params["capex_per_kw"],
        opex_per_kw_yr=params["opex_per_kw_yr"],
        electricity_price=params["electricity_price"],
        capacity_factor=params["capacity_factor"],
        degradation_rate=params["degradation_rate"],
        debt_ratio=params["debt_ratio"],
        interest_rate=params["interest_rate"],
        tax_rate=params["tax_rate"],
        project_life=params["project_life"],
    )


def _payback_years(cashflows) -> float:
    """First year whose cumulative cashflow turns positive, else 99."""
    return float(next((i for i, cf in enumerate(cashflows) if sum(cashflows[:i + 1]) > 0), 99))


def _dscr_fields(schedule):
    """DSCR minimum/average from a yearly schedule, plus a null note."""
    dscr = calc_dscr(schedule)
    note = None
    if dscr["dscr_min"] is None:
        note = "No debt service in any year (e.g. debt_ratio = 0), so DSCR is null."
    return dscr["dscr_min"], dscr["dscr_avg"], note


@router.post("/solar", response_model=FinancialModelResponse)
async def solar_finance(
    body: SolarFinanceRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Calculate financial metrics for solar project."""
    params = _solar_params(body)
    cashflows = _solar_build(params)
    irr = calc_irr(cashflows)
    npv = calc_npv(0.08, cashflows)
    annual_gen = body.capacity_mw * 1000 * 8760 * body.capacity_factor
    capex_total = body.capacity_mw * 1_000_000 * body.capex_per_w
    opex_total = body.capacity_mw * 1000 * body.opex_per_kw_yr
    lcoe = calc_lcoe(capex_total, opex_total, annual_gen)
    payback = _payback_years(cashflows)

    schedule = annual_schedule(
        capex=capex_total,
        debt=capex_total * body.debt_ratio,
        annual_gen=annual_gen,
        opex_annual=opex_total,
        electricity_price=body.electricity_price,
        degradation_rate=body.degradation_rate,
        interest_rate=body.interest_rate,
        tax_rate=body.tax_rate,
        project_life=body.project_life,
        itc_rate=body.itc_rate,
    )
    dscr_min, dscr_avg, dscr_note = _dscr_fields(schedule)

    sensitivity = calc_sensitivity(
        _solar_build,
        params,
        {
            "electricity_price": "electricity_price",
            "capacity_factor": "capacity_factor",
            "capex_per_w": "capex",
        },
    )

    if "capacity_factor" in body.model_fields_set:
        cf_note = None
    else:
        cf_note = (
            "Capacity factor 0.22 is the optimistic default "
            "(about 1,927 kWh/kW/year); provide a site-specific value "
            "for a realistic estimate."
        )

    return FinancialModelResponse(
        irr=irr,
        npv=npv,
        lcoe=lcoe,
        payback_years=payback,
        equity_irr=irr,
        dscr_min=dscr_min,
        dscr_avg=dscr_avg,
        dscr_note=dscr_note,
        capacity_factor=body.capacity_factor,
        capacity_factor_note=cf_note,
        model_note=(
            f"Solar cashflow model: ITC {body.itc_rate:.0%} in year 1 only, "
            "straight-line principal, interest on the remaining debt "
            f"balance, tax {body.tax_rate:.0%}, degradation "
            f"{body.degradation_rate:.1%}/yr, NPV discounted at 8%, "
            "LCOE discounted at 8%."
        ),
        cashflows=cashflows[1:],
        sensitivity=sensitivity,
    )


@router.post("/wind", response_model=FinancialModelResponse)
async def wind_finance(
    body: WindFinanceRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Calculate financial metrics for wind project."""
    params = _wind_params(body)
    cashflows = _wind_build(params)
    irr = calc_irr(cashflows)
    npv = calc_npv(0.08, cashflows)
    capex = body.capacity_mw * 1000 * body.capex_per_kw  # USD
    annual_gen = body.capacity_mw * 1000 * 8760 * body.wind_capacity_factor  # kWh/yr
    annual_opex = body.capacity_mw * 1000 * body.opex_per_kw_yr  # USD
    lcoe = calc_lcoe(capex, annual_opex, annual_gen)
    payback = _payback_years(cashflows)

    schedule = annual_schedule(
        capex=capex,
        debt=capex * body.debt_ratio,
        annual_gen=annual_gen,
        opex_annual=annual_opex,
        electricity_price=body.electricity_price,
        degradation_rate=body.degradation_rate,
        interest_rate=body.interest_rate,
        tax_rate=body.tax_rate,
        project_life=body.project_life,
        itc_rate=0.0,
    )
    dscr_min, dscr_avg, dscr_note = _dscr_fields(schedule)

    sensitivity = calc_sensitivity(
        _wind_build,
        params,
        {
            "electricity_price": "electricity_price",
            "capacity_factor": "capacity_factor",
            "capex_per_kw": "capex",
        },
    )

    if "wind_capacity_factor" in body.model_fields_set:
        cf_note = None
    else:
        cf_note = (
            "Wind capacity factor 0.35 is the default; provide a "
            "site-specific value for a realistic estimate."
        )

    return FinancialModelResponse(
        irr=irr,
        npv=npv,
        lcoe=lcoe,
        payback_years=payback,
        equity_irr=irr,
        dscr_min=dscr_min,
        dscr_avg=dscr_avg,
        dscr_note=dscr_note,
        capacity_factor=body.wind_capacity_factor,
        capacity_factor_note=cf_note,
        model_note=(
            "Wind cashflow model: same model as solar — generation "
            f"degrades {body.degradation_rate:.1%}/yr, tax "
            f"{body.tax_rate:.0%}, no ITC, debt {body.debt_ratio:.0%} at "
            f"{body.interest_rate:.0%}, NPV discounted at 8%, LCOE "
            "discounted at 8%."
        ),
        cashflows=cashflows[1:],
        sensitivity=sensitivity,
    )


@router.post("/compare")
async def compare_scenarios(
    scenarios: list = Body(..., embed=True),
    user_id: str = Depends(get_current_user_id),
):
    """Compare multiple financial scenarios side-by-side."""
    results = []
    for i, scenario in enumerate(scenarios):
        s_type = scenario.get("type", "solar")
        if s_type == "solar":
            req = SolarFinanceRequest(**scenario)
            cashflows = _solar_build(_solar_params(req))
            irr = calc_irr(cashflows)
            npv = calc_npv(0.08, cashflows)
            annual_gen = req.capacity_mw * 1000 * 8760 * req.capacity_factor
            capex_total = req.capacity_mw * 1_000_000 * req.capex_per_w
            opex_total = req.capacity_mw * 1000 * req.opex_per_kw_yr
            lcoe = calc_lcoe(capex_total, opex_total, annual_gen)
            payback = _payback_years(cashflows)
            results.append({
                "scenario_id": i + 1,
                "name": scenario.get("name", f"Scenario {i+1}"),
                "irr": round(irr, 2),
                "npv": round(npv, 2),
                "lcoe": round(lcoe, 4),
                "payback_years": round(payback, 1),
            })
        else:
            req = WindFinanceRequest(**scenario)
            cashflows = _wind_build(_wind_params(req))
            irr = calc_irr(cashflows)
            npv = calc_npv(0.08, cashflows)
            capex = req.capacity_mw * 1000 * req.capex_per_kw
            annual_gen = req.capacity_mw * 1000 * 8760 * req.wind_capacity_factor
            annual_opex = req.capacity_mw * 1000 * req.opex_per_kw_yr
            lcoe = calc_lcoe(capex, annual_opex, annual_gen)
            payback = _payback_years(cashflows)
            results.append({
                "scenario_id": i + 1,
                "name": scenario.get("name", f"Scenario {i+1}"),
                "irr": round(irr, 2),
                "npv": round(npv, 2),
                "lcoe": round(lcoe, 4),
                "payback_years": round(min(payback, 99), 1),
            })

    # Sort by IRR descending
    results.sort(key=lambda x: x["irr"], reverse=True)
    return {"comparison": results, "best": results[0]["name"] if results else None}


@router.get("/models/{project_id}")
async def get_financial_models(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get all financial models for a project."""
    from sqlalchemy import select
    from app.models.database import FinancialModel, Project

    # Verify project belongs to user
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == user_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    result = await db.execute(
        select(FinancialModel).where(FinancialModel.project_id == project_id)
    )
    models = result.scalars().all()
    return {"models": [m for m in models]}

@router.post("/models/{project_id}")
async def save_financial_model(
    project_id: str,
    body: Union[SolarFinanceRequest, WindFinanceRequest],
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Save a financial model for a project."""
    from sqlalchemy import select
    from app.models.database import FinancialModel, Project
    import uuid
    from datetime import datetime, timezone

    # Verify project belongs to user
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == user_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    is_solar = hasattr(body, 'capex_per_w')
    scenario_name = getattr(body, 'name', None) if hasattr(body, 'name') else None

    # Build cashflows and compute metrics
    if is_solar:
        cashflows = _solar_build(_solar_params(body))
        irr = calc_irr(cashflows)
        npv = calc_npv(0.08, cashflows)
        capex_total = body.capacity_mw * 1_000_000 * body.capex_per_w
        opex_total = body.capacity_mw * 1000 * body.opex_per_kw_yr
        annual_gen = body.capacity_mw * 1000 * 8760 * body.capacity_factor
        lcoe = calc_lcoe(capex_total, opex_total, annual_gen)
        payback = _payback_years(cashflows)
    else:
        req: WindFinanceRequest = body
        cashflows = _wind_build(_wind_params(req))
        irr = calc_irr(cashflows)
        npv = calc_npv(0.08, cashflows)
        capex = req.capacity_mw * 1000 * req.capex_per_kw
        annual_gen = req.capacity_mw * 1000 * 8760 * req.wind_capacity_factor
        annual_opex = req.capacity_mw * 1000 * req.opex_per_kw_yr
        lcoe = calc_lcoe(capex, annual_opex, annual_gen)
        payback = _payback_years(cashflows)

    model = FinancialModel(
        id=str(uuid.uuid4()),
        project_id=project_id,
        scenario_name=scenario_name or "Default",
        capacity_mw=body.capacity_mw,
        capex_per_w=body.capex_per_w if is_solar else body.capex_per_kw / 1000,
        opex_per_kw_yr=body.opex_per_kw_yr,
        electricity_price=body.electricity_price,
        irr=round(irr, 2),
        npv=round(npv, 2),
        lcoe=round(lcoe, 4),
        payback_years=round(min(payback, 99), 1),
        capacity_factor=getattr(body, 'capacity_factor', None) or getattr(body, 'wind_capacity_factor', None),
        created_at=datetime.now(timezone.utc),
    )
    db.add(model)
    await db.flush()
    await db.refresh(model)
    return model
