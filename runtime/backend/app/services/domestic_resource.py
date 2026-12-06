"""国内用户请求只读本地辐照/风速样本或批量导入缓存。

本模块不发起 HTTP，也不导入 nasa_batch_import（那个模块才允许在开关打开时
访问 power.larc.nasa.gov）。种子数据是 31 个省会坐标点的 NASA POWER 气候态月均值离线缓存（2001–2025，
卫星与再分析产品，不是地面气象站实测），来源与偏差说明见 domestic_resources.json 的 license_note / source。
"""
from __future__ import annotations

import json
import math
import os
from functools import lru_cache
from pathlib import Path

_SEED = Path(__file__).resolve().parents[2] / "data" / "domestic_resources.json"


class DomesticResourceNotLoaded(LookupError):
    """坐标附近没有已加载的国内样本或批量缓存。"""

    code = "DOMESTIC_RESOURCE_NOT_LOADED"
    message = "该坐标的辐照数据尚未加载。请改用已覆盖的省会坐标，或等待服务端批量导入完成。"


@lru_cache(maxsize=1)
def _seed() -> dict:
    return json.loads(_SEED.read_text(encoding="utf-8"))


def _cache_rows() -> list[dict]:
    raw = os.environ.get("NENGJIAN_RESOURCE_CACHE", "")
    if not raw:
        return []
    path = Path(raw)
    if not path.is_file():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    rows = payload.get("stations") or payload.get("points") or []
    return [row for row in rows if isinstance(row, dict) and "lat" in row and "lng" in row]


def _stations() -> list[dict]:
    return list(_cache_rows()) + list(_seed().get("stations") or [])


def _distance(row: dict, lat: float, lng: float) -> float | None:
    try:
        return math.hypot(float(row["lat"]) - lat, float(row["lng"]) - lng)
    except (TypeError, ValueError, KeyError):
        return None


def _nearest(lat: float, lng: float) -> dict | None:
    limit = float(_seed().get("match_degrees") or 0.85)
    best = None
    best_d = limit
    for row in _stations():
        d = _distance(row, lat, lng)
        if d is None:
            continue
        if d <= best_d:
            best, best_d = row, d
    return best


def _interpolate(lat: float, lng: float) -> dict | None:
    """31 个省级城市之外、许可不允许编造新测点时，用邻近样本插值并标明。"""
    ranked = []
    for row in _stations():
        monthly = list(row.get("monthly_ghi") or [])
        d = _distance(row, lat, lng)
        if d is None or len(monthly) != 12:
            continue
        ranked.append((d, row))
    ranked.sort(key=lambda item: item[0])
    if len(ranked) < 2 or ranked[0][0] > 3.5:
        return None
    pair = ranked[:2]
    weights = [1.0 / (d + 0.05) for d, _row in pair]
    total = sum(weights)
    monthly = []
    for index in range(12):
        monthly.append(sum(weights[i] * float(pair[i][1]["monthly_ghi"][index]) for i in range(2)) / total)
    names = "、".join(f"{row.get('province') or ''}{row.get('city') or ''}" for _d, row in pair)
    note = (_seed().get("license_note") or "") + " 数值由邻近两个省会的 NASA POWER 气候态按距离加权，不是该点实测，也不是该点的 NASA POWER 网格值。"
    return {
        "lat": lat,
        "lng": lng,
        "city": "插值",
        "province": pair[0][1].get("province"),
        "ghi_annual": sum(monthly),
        "monthly_ghi": monthly,
        "avg_temp": sum(weights[i] * float(pair[i][1].get("avg_temp") or 15) for i in range(2)) / total,
        "monthly_temp": [sum(weights[i] * float((pair[i][1].get("monthly_temp") or [15] * 12)[index]) for i in range(2)) / total for index in range(12)],
        "mean_wind_100m": sum(weights[i] * float(pair[i][1].get("mean_wind_100m") or 0) for i in range(2)) / total,
        "monthly_wind_100m": [sum(weights[i] * float((pair[i][1].get("monthly_wind_100m") or [0] * 12)[index]) for i in range(2)) / total for index in range(12)],
        "provenance": "邻近样本插值（不是该坐标实测）",
        "license_note": note,
        "station_note": f"由 {names} 插值，请求坐标为 {lat},{lng}",
        "interpolated": True,
    }


def lookup(lat: float, lng: float) -> dict:
    row = _nearest(lat, lng) or _interpolate(lat, lng)
    if row is None:
        raise DomesticResourceNotLoaded(DomesticResourceNotLoaded.message)
    monthly = list(row.get("monthly_ghi") or [])
    if len(monthly) != 12:
        raise DomesticResourceNotLoaded(DomesticResourceNotLoaded.message)
    return {
        "lat": lat,
        "lng": lng,
        "station_city": row.get("city"),
        "station_province": row.get("province"),
        "ghi_annual": float(row.get("ghi_annual") or sum(monthly)),
        "monthly_ghi": [float(v) for v in monthly],
        "avg_temp": float(row.get("avg_temp") or 15),
        "monthly_temp": list(row.get("monthly_temp") or [float(row.get("avg_temp") or 15)] * 12),
        "mean_wind_100m": float(row.get("mean_wind_100m") or 0),
        "monthly_wind_100m": [float(v) for v in (row.get("monthly_wind_100m") or [float(row.get("mean_wind_100m") or 0)] * 12)],
        "data_source": row.get("provenance") or "离线样本：NASA POWER 气候态月均值（省会坐标点）",
        "license_note": row.get("license_note") or _seed().get("license_note"),
        "station_note": row.get("station_note") or f"匹配 {row.get('province') or ''}{row.get('city') or ''}，返回坐标为请求坐标",
    }


def _emission_fields(province: str | None) -> dict:
    from app.services.emission_units import resolve_grid_factor

    factor, sentence = resolve_grid_factor(province)
    return {
        "emission_factor_kg_per_kwh": factor,
        "emission_factor_note": sentence,
    }


def _generic_capacity_factor(mean_speed: float, weibull_k: float) -> float:
    from app.utils.wind_calculations import estimate_capacity_factor

    return estimate_capacity_factor(mean_speed, weibull_k=weibull_k)


def solar_response_fields(lat: float, lng: float) -> dict:
    row = lookup(lat, lng)
    annual = row["ghi_annual"]
    monthly = row["monthly_ghi"]
    from app.services.erbs import split_year
    from app.services.solar_grade_gb31155 import grade as gb31155_grade

    split = split_year(monthly, lat)
    g = gb31155_grade(annual)
    klass, score = g["resource_class"], g["score"]
    dni = split["dni_estimate"]
    return {
        "lat": lat,
        "lng": lng,
        "gb_grade": g["gb_grade"],
        "gb_grade_label": g["gb_grade_label"],
        "grading_standard": g["grading_standard"],
        "ghi": round(annual, 1),
        "dni": round(dni, 1) if dni is not None else 0.0,
        "dhi": round(split["dhi"], 1),
        "beam_horizontal": round(split["beam_horizontal"], 1),
        "irradiance_model": split["model"],
        "dni_note": split["note"],
        "dni_months_estimated": split["dni_months_estimated"],
        "peak_sun_hours": round(annual / 365, 2),
        "optimal_tilt": round(abs(lat) * 0.76 + 3.1, 1),
        "avg_temperature": round(row["avg_temp"], 1),
        "resource_class": klass,
        "score": score,
        "data_source": row["data_source"],
        "monthly_ghi": [round(v, 1) for v in monthly],
    } | _emission_fields(row.get("station_province"))


def nasa_shaped(lat: float, lng: float) -> dict:
    row = lookup(lat, lng)
    annual = row["ghi_annual"]
    from app.services.erbs import split_year

    split = split_year(row["monthly_ghi"], lat)
    dni = split["dni_estimate"]
    return {
        "ghi_annual": round(annual, 1),
        "dni_annual": round(dni, 1) if dni is not None else 0.0,
        "dhi_annual": round(split["dhi"], 1),
        "beam_horizontal": round(split["beam_horizontal"], 1),
        "irradiance_model": split["model"],
        "dni_note": split["note"],
        "temp_avg": round(row["avg_temp"], 1),
        "data_source": row["data_source"],
        "data_period": "domestic-seed",
        "license_note": row["license_note"],
        "station_note": row["station_note"],
    }


def wind_response_fields(lat: float, lng: float) -> dict:
    row = lookup(lat, lng)
    monthly = row["monthly_wind_100m"] or [row["mean_wind_100m"]] * 12
    if len(monthly) != 12:
        monthly = [row["mean_wind_100m"]] * 12
    mean_speed = sum(monthly) / 12
    if mean_speed <= 0:
        raise DomesticResourceNotLoaded(DomesticResourceNotLoaded.message)
    from app.services.wind_grade_gbt18710 import assess as gbt18710_assess

    from app.utils.wind_calculations import POWER_CURVE_NOTE_ZH

    k = 2.0
    c_weibull = mean_speed / 0.886
    g = gbt18710_assess(monthly, height_m=100.0)
    wpd = g["wind_power_density"]
    klass, score = g["resource_class"], g["score"]
    return {
        "lat": lat,
        "lng": lng,
        "mean_speed": round(mean_speed, 2),
        "weibull_k": round(k, 2),
        "weibull_c": round(c_weibull, 2),
        "wind_power_density": round(wpd, 1),
        "turbulence_intensity": 0.11,
        "resource_class": klass,
        "score": round(score, 1),
        "monthly_speed": [round(v, 1) for v in monthly],
        "data_source": row["data_source"],
        "wind_power_density_50m": g["wind_power_density_50m"],
        "gb_grade": g["gb_grade"],
        "gb_grade_label": g["gb_grade_label"],
        "grading_standard": g["grading_standard"],
        "wpd_method": g["wpd_method"],
        "verification_status": "unverified",
        "verification_note": "未核验：风速来自省级离线样本或再分析，不是测风塔实测，也未接入厂商功率曲线。国内测算使用人民币，不套用美国 ITC。",
        "capacity_factor_generic": round(_generic_capacity_factor(mean_speed, k), 4),
        "power_curve_note": POWER_CURVE_NOTE_ZH,
    }
