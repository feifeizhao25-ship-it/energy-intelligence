"""Sensitivity of /finance IRR and payback to price, capex, hours and self-use ratio."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.schemas.finance import SolarFinanceRequest, StorageFinanceRequest, WindFinanceRequest


def _round_irr(value):
    return None if value is None else round(float(value), 4)


def _round_payback(value):
    return None if value is None else round(float(value), 2)


def _solar_metrics(body: SolarFinanceRequest, *, en: bool) -> dict:
    from app.services.finance_calc import power_metrics

    return power_metrics(body, wind=False, en=en)


def _wind_metrics(body: WindFinanceRequest, *, en: bool) -> dict:
    from app.services.finance_calc import power_metrics

    return power_metrics(body, wind=True, en=en)


def _storage_metrics(body: StorageFinanceRequest, *, en: bool) -> dict:
    from app.services.finance_calc import storage_response

    shown = storage_response(body, en)
    return {"irr": shown.irr, "payback_years": shown.payback_years, "npv": shown.npv}


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _scenario(name: str, change: str, metrics: dict) -> dict:
    return {
        "factor": name,
        "change": change,
        "irr": _round_irr(metrics.get("irr")),
        "payback_years": _round_payback(metrics.get("payback_years")),
        "npv": None if metrics.get("npv") is None else round(float(metrics["npv"]), 2),
    }


def solar_sensitivity(body: SolarFinanceRequest, *, en: bool = False, self_use_ratio: float | None = None,
                      self_use_price: float | None = None, feed_in_price: float | None = None) -> dict:
    base = _solar_metrics(body, en=en)
    rows = [_scenario("基准", "0%", base)]

    def run(**updates):
        payload = body.model_dump()
        payload.update(updates)
        return _solar_metrics(SolarFinanceRequest(**payload), en=en)

    rows.append(_scenario("电价", "-10%", run(electricity_price=body.electricity_price * 0.9)))
    rows.append(_scenario("电价", "+10%", run(electricity_price=body.electricity_price * 1.1)))
    rows.append(_scenario("造价", "-10%", run(capex_per_w=body.capex_per_w * 0.9)))
    rows.append(_scenario("造价", "+10%", run(capex_per_w=body.capex_per_w * 1.1)))
    hours_down = _clamp(body.capacity_factor * 0.9, 0.10, 0.35)
    hours_up = _clamp(body.capacity_factor * 1.1, 0.10, 0.35)
    rows.append(_scenario("利用小时数", "-10%", run(capacity_factor=hours_down)))
    rows.append(_scenario("利用小时数", "+10%", run(capacity_factor=hours_up)))
    if self_use_ratio is not None and self_use_price and feed_in_price:
        def blended(ratio: float) -> float:
            ratio = _clamp(ratio, 0.0, 1.0)
            return ratio * self_use_price + (1.0 - ratio) * feed_in_price

        rows.append(_scenario("自用比例", "-10%", run(electricity_price=blended(self_use_ratio * 0.9))))
        rows.append(_scenario("自用比例", "+10%", run(electricity_price=blended(self_use_ratio * 1.1))))
    return {
        "source": "/api/v1/finance/solar",
        "kind": "solar",
        "base": {"irr": _round_irr(base.get("irr")), "payback_years": _round_payback(base.get("payback_years"))},
        "scenarios": rows,
        "assumption": "各情景只改一项输入，其余假设与本次测算相同。结果来自财务测算接口，仅供前期核对。",
    }


def wind_sensitivity(body: WindFinanceRequest, *, en: bool = False) -> dict:
    base = _wind_metrics(body, en=en)
    rows = [_scenario("基准", "0%", base)]

    def run(**updates):
        payload = body.model_dump()
        payload.update(updates)
        return _wind_metrics(WindFinanceRequest(**payload), en=en)

    rows.append(_scenario("电价", "-10%", run(electricity_price=body.electricity_price * 0.9)))
    rows.append(_scenario("电价", "+10%", run(electricity_price=body.electricity_price * 1.1)))
    rows.append(_scenario("造价", "-10%", run(capex_per_kw=body.capex_per_kw * 0.9)))
    rows.append(_scenario("造价", "+10%", run(capex_per_kw=body.capex_per_kw * 1.1)))
    hours_down = _clamp(body.wind_capacity_factor * 0.9, 0.10, 0.60)
    hours_up = _clamp(body.wind_capacity_factor * 1.1, 0.10, 0.60)
    rows.append(_scenario("利用小时数", "-10%", run(wind_capacity_factor=hours_down)))
    rows.append(_scenario("利用小时数", "+10%", run(wind_capacity_factor=hours_up)))
    return {
        "source": "/api/v1/finance/wind",
        "kind": "wind",
        "base": {"irr": _round_irr(base.get("irr")), "payback_years": _round_payback(base.get("payback_years"))},
        "scenarios": rows,
        "assumption": "各情景只改一项输入，其余假设与本次测算相同。结果来自财务测算接口，仅供前期核对。",
    }


def storage_sensitivity(body: StorageFinanceRequest, *, en: bool = False) -> dict:
    base = _storage_metrics(body, en=en)
    rows = [_scenario("基准", "0%", base)]

    def run(**updates):
        payload = body.model_dump()
        payload.update(updates)
        return _storage_metrics(StorageFinanceRequest(**payload), en=en)

    peak_down = max(body.offpeak_price_per_mwh + 0.01, body.peak_price_per_mwh * 0.9)
    rows.append(_scenario("电价", "-10%", run(peak_price_per_mwh=peak_down)))
    rows.append(_scenario("电价", "+10%", run(peak_price_per_mwh=body.peak_price_per_mwh * 1.1)))
    rows.append(_scenario("造价", "-10%", run(capex_per_kwh=body.capex_per_kwh * 0.9)))
    rows.append(_scenario("造价", "+10%", run(capex_per_kwh=body.capex_per_kwh * 1.1)))
    cycles_down = max(1.0, body.cycles_per_year * 0.9)
    cycles_up = min(730.0, body.cycles_per_year * 1.1)
    rows.append(_scenario("利用小时数", "-10%", run(cycles_per_year=cycles_down)))
    rows.append(_scenario("利用小时数", "+10%", run(cycles_per_year=cycles_up)))
    return {
        "source": "/api/v1/finance/storage",
        "kind": "storage",
        "base": {"irr": _round_irr(base.get("irr")), "payback_years": _round_payback(base.get("payback_years"))},
        "scenarios": rows,
        "assumption": "储能利用小时数按年循环次数折算。各情景只改一项输入，结果来自财务测算接口，仅供前期核对。",
    }


def attach_generation(metrics: dict, *, capacity_mw: float, capacity_factor: float) -> dict:
    annual_mwh = float(capacity_mw) * 8760.0 * float(capacity_factor)
    monthly = [round(annual_mwh / 12.0, 4) for _ in range(12)]
    out = dict(metrics)
    out["annual_generation_mwh"] = round(annual_mwh, 4)
    out["monthly_generation_mwh"] = monthly
    out["monthly_generation_note"] = "按容量因子折算的年发电量均分到十二个月，不是现场逐月实测。"
    return out


def deepcopy_request(body: Any) -> Any:
    return deepcopy(body)
