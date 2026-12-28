import math
from typing import List


def calc_irr(cashflows: List[float], max_iter: int = 1000, tol: float = 1e-7) -> float:
    """Newton-Raphson IRR calculation with overflow protection."""
    if len(cashflows) < 2:
        return 0.0

    rate = 0.1  # initial guess
    for _ in range(max_iter):
        # Compute NPV using iterative division (avoids power overflow)
        npv = 0.0
        dnpv = 0.0
        divisor = 1.0
        for t, cf in enumerate(cashflows):
            npv += cf / divisor
            if t > 0:
                dnpv += -t * cf / (divisor * (1 + rate))
            divisor *= (1 + rate)

        if abs(dnpv) < 1e-15:
            break
        new_rate = rate - npv / dnpv
        if abs(new_rate - rate) < tol:
            return round(new_rate * 100, 4)
        rate = new_rate
    return round(rate * 100, 4)


def calc_npv(rate: float, cashflows: List[float]) -> float:
    """Net Present Value — iterative to avoid overflow."""
    npv = 0.0
    divisor = 1.0
    for cf in cashflows:
        npv += cf / divisor
        divisor *= (1 + rate)
    return round(npv, 2)


def calc_lcoe(
    capex: float,
    opex_annual: float,
    annual_generation_kwh: float,
    discount_rate: float = 0.08,
    project_life: int = 25,
    degradation_rate: float = 0.005,
) -> float:
    """Levelized Cost of Energy ($/kWh) — scaled to avoid overflow."""
    # Work in millions to avoid overflow
    scale = 1_000_000.0  # work in USD millions
    capex_m = capex / scale
    opex_m = opex_annual / scale

    pv_cost = capex_m
    pv_energy = 0.0
    divisor = 1.0
    for t in range(1, project_life + 1):
        divisor *= (1 + discount_rate)
        pv_cost += opex_m / divisor
        energy = annual_generation_kwh * (1 - degradation_rate) ** t
        pv_energy += energy / divisor

    return round((pv_cost * scale) / pv_energy, 4) if pv_energy > 0 else 0.0


def calc_optimal_cleaning_interval(
    cleaning_cost_usd: float,
    daily_revenue_usd: float,
    soiling_rate_pct_per_day: float,
) -> int:
    """Optimal cleaning interval (days)."""
    if daily_revenue_usd <= 0 or soiling_rate_pct_per_day <= 0:
        return 30
    days = math.sqrt(2 * cleaning_cost_usd / (daily_revenue_usd * soiling_rate_pct_per_day / 100))
    return max(1, round(days))


def build_solar_cashflows(
    capacity_mw: float,
    capex_per_w: float,
    opex_per_kw_yr: float,
    electricity_price: float,
    itc_rate: float,
    capacity_factor: float,
    degradation_rate: float,
    debt_ratio: float,
    interest_rate: float,
    tax_rate: float,
    project_life: int,
) -> List[float]:
    """Build annual equity cashflows for a solar project (USD)."""
    capex = capacity_mw * 1_000_000 * capex_per_w  # USD
    equity = capex * (1 - debt_ratio)
    debt = capex * debt_ratio
    annual_gen = capacity_mw * 1000 * 8760 * capacity_factor  # kWh/yr

    cashflows = [-equity]  # year 0: equity investment
    debt_balance = debt
    for yr in range(1, project_life + 1):
        generation = annual_gen * (1 - degradation_rate) ** (yr - 1)
        revenue = generation * electricity_price / 1000  # USD
        opex = capacity_mw * 1000 * opex_per_kw_yr  # USD
        interest = debt_balance * interest_rate
        principal = debt / project_life
        ebitda = revenue - opex
        ebt = ebt_d = ebitda - interest
        itc_benefit = capex * itc_rate if yr == 1 else 0
        tax = max(0, ebt_d * tax_rate) - itc_benefit
        net_income = ebt_d - tax
        cashflow = net_income + principal  # add back principal repayment
        cashflows.append(cashflow)
        debt_balance = max(0, debt_balance - principal)

    return cashflows


def annual_schedule(
    capex: float,
    debt: float,
    annual_gen: float,
    opex_annual: float,
    electricity_price: float,
    degradation_rate: float,
    interest_rate: float,
    tax_rate: float,
    project_life: int,
    itc_rate: float = 0.0,
) -> List[dict]:
    """Year-by-year schedule (USD) mirroring build_solar_cashflows arithmetic.

    Returns one dict per project year with generation, revenue, opex,
    interest, principal, debt_service, ebitda, ebt, itc_benefit, tax,
    net_income, cashflow and cfads (cash flow available for debt service
    = revenue - opex - tax).
    """
    schedule = []
    debt_balance = debt
    for yr in range(1, project_life + 1):
        generation = annual_gen * (1 - degradation_rate) ** (yr - 1)
        revenue = generation * electricity_price / 1000  # USD
        opex = opex_annual  # USD
        interest = debt_balance * interest_rate
        principal = debt / project_life
        ebitda = revenue - opex
        ebt = ebitda - interest
        itc_benefit = capex * itc_rate if yr == 1 else 0
        tax = max(0, ebt * tax_rate) - itc_benefit
        net_income = ebt - tax
        cashflow = net_income + principal  # add back principal repayment
        schedule.append({
            "year": yr,
            "generation": generation,
            "revenue": revenue,
            "opex": opex,
            "interest": interest,
            "principal": principal,
            "debt_service": interest + principal,
            "ebitda": ebitda,
            "ebt": ebt,
            "itc_benefit": itc_benefit,
            "tax": tax,
            "net_income": net_income,
            "cashflow": cashflow,
            "cfads": revenue - opex - tax,
        })
        debt_balance = max(0, debt_balance - principal)
    return schedule


def build_wind_cashflows(
    capacity_mw: float,
    capex_per_kw: float,
    opex_per_kw_yr: float,
    electricity_price: float,
    capacity_factor: float,
    degradation_rate: float,
    debt_ratio: float,
    interest_rate: float,
    tax_rate: float,
    project_life: int,
) -> List[float]:
    """Build annual equity cashflows for a wind project (USD).

    Same cashflow model as solar (build_solar_cashflows / annual_schedule):
    generation degrades each year, interest on the remaining debt balance,
    straight-line principal, tax at tax_rate, no ITC for wind.
    """
    capex = capacity_mw * 1000 * capex_per_kw  # USD
    equity = capex * (1 - debt_ratio)
    debt = capex * debt_ratio
    annual_gen = capacity_mw * 1000 * 8760 * capacity_factor  # kWh/yr
    opex_annual = capacity_mw * 1000 * opex_per_kw_yr  # USD
    schedule = annual_schedule(
        capex=capex,
        debt=debt,
        annual_gen=annual_gen,
        opex_annual=opex_annual,
        electricity_price=electricity_price,
        degradation_rate=degradation_rate,
        interest_rate=interest_rate,
        tax_rate=tax_rate,
        project_life=project_life,
        itc_rate=0.0,
    )
    return [-equity] + [y["cashflow"] for y in schedule]


def calc_dscr(schedule: List[dict]) -> dict:
    """Debt service coverage ratio from a yearly schedule.

    DSCR = CFADS / debt service per year, where CFADS = revenue - opex - tax
    and debt service = interest + principal. Returns the minimum and mean
    DSCR over the years that have a debt service, plus the per-year values
    (None for a year with no debt service). All three are None when no year
    has a debt service (e.g. debt_ratio = 0).
    """
    by_year = []
    values = []
    for y in schedule:
        ds = y["debt_service"]
        if ds and ds > 0:
            d = y["cfads"] / ds
            by_year.append(round(d, 4))
            values.append(d)
        else:
            by_year.append(None)
    if not values:
        return {"dscr_min": None, "dscr_avg": None, "dscr_by_year": by_year}
    return {
        "dscr_min": round(min(values), 4),
        "dscr_avg": round(sum(values) / len(values), 4),
        "dscr_by_year": by_year,
    }


def calc_sensitivity(
    build_fn,
    base_params: dict,
    param_map: dict,
    npv_rate: float = 0.08,
) -> dict:
    """Recompute IRR/NPV per scenario instead of scaling the base result.

    For each variable in param_map, apply -20%/-10%/+10%/+20% to the base
    value, rebuild the cashflows with build_fn(params) and recompute IRR
    (calc_irr) and NPV (calc_npv). param_map maps the variable name to the
    scenario label used in the response (e.g. "electricity_price" ->
    "electricity_price").
    """
    result = {}
    for var, label in param_map.items():
        scenarios = {}
        for pct in (-0.20, -0.10, 0.10, 0.20):
            params = dict(base_params)
            params[var] = base_params[var] * (1 + pct)
            cashflows = build_fn(params)
            tag = f"{pct:+.0%}"
            scenarios[tag] = {
                "irr": calc_irr(cashflows),
                "npv": calc_npv(npv_rate, cashflows),
            }
        result[label] = scenarios
    return result
