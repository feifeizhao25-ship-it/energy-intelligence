"""Avoided emissions use only a caller-supplied factor. No provincial table is built in."""

MISSING = (
    "No grid emission factor was supplied, so no avoided-emissions figure is stated. "
    "Provide the factor and its source (for example the national or regional grid operator's published value) to compute it."
)


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def avoided_emissions_paragraph(generation_mwh, factor_t_per_mwh, life_years=None) -> str:
    if not _number(generation_mwh) or not _number(factor_t_per_mwh):
        return MISSING
    if generation_mwh <= 0 or factor_t_per_mwh <= 0:
        return MISSING
    total = generation_mwh * factor_t_per_mwh
    if _number(life_years) and life_years > 0:
        span = f"{total * life_years:,.0f} tCO2 over {life_years:g} years"
    else:
        span = "no project life was supplied, so no lifetime total is stated"
    return (
        f"Avoided emissions are computed as annual generation x grid emission factor: "
        f"{generation_mwh:,.0f} MWh x {factor_t_per_mwh} tCO2/MWh = {total:,.0f} tCO2 per year "
        f"({span}, before degradation). The result is a calculation under the stated factor, not a certification. "
        "No provincial factor is assumed."
    )
