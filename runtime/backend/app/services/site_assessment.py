"""地图选址辅助初评。

只汇总已入库的省级离线资源样本和已核验电价库。没有样本时如实说明，
不编造现场勘测、并网容量或到户电价。
"""
from __future__ import annotations

import os
from pathlib import Path

from app.services.domestic_resource import DomesticResourceNotLoaded, lookup, nearest_sample
from app.services.electricity_prices import connect, load_seed_into_db, query_policy

DISCLAIMER = "初评结果仅供参考，不构成投资建议或现场勘测结论"
UNVERIFIED_TARIFF = "待审核/请手动输入"
RESOURCE_UPDATED = "2026-11"
NO_COMPLIANT_SOURCE = "暂无合规数据源"

_DEFAULT_PRICE_DB = Path(__file__).resolve().parents[2] / "data" / "electricity_prices.sqlite"


def _price_db() -> Path:
    return Path(os.environ.get("NENGJIAN_PRICE_DB") or _DEFAULT_PRICE_DB)


def _normalize_province(name: str | None) -> str:
    raw = (name or "").strip()
    if not raw:
        return ""
    if raw.startswith("河北"):
        return "河北"
    for suffix in ("壮族自治区", "回族自治区", "维吾尔自治区", "自治区", "特别行政区", "省", "市"):
        if raw.endswith(suffix) and len(raw) > len(suffix):
            return raw[: -len(suffix)]
    return raw


def tariff_reference(province: str | None) -> dict:
    """复用已核验省级分时电价库。未核验或无来源时明示待审核，不给默认电价数字。"""
    key = _normalize_province(province)
    if not key:
        return {
            "province": "",
            "status": UNVERIFIED_TARIFF,
            "usable_as_default": False,
            "message": UNVERIFIED_TARIFF,
            "source_url": "",
            "source_title": "",
            "effective_date": None,
            "as_of": None,
        }
    path = _price_db()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(path)
    try:
        load_seed_into_db(conn)
        item = query_policy(conn, key)
    finally:
        conn.close()
    if not item:
        return {
            "province": key,
            "status": UNVERIFIED_TARIFF,
            "usable_as_default": False,
            "message": UNVERIFIED_TARIFF,
            "source_url": "",
            "source_title": "",
            "effective_date": None,
            "as_of": None,
        }
    verified = item.get("verification_status") == "verified" and bool(item.get("source_url"))
    usable = bool(item.get("usable_as_default"))
    if not verified:
        message = UNVERIFIED_TARIFF
        status = UNVERIFIED_TARIFF
    elif not usable:
        message = "已核验分时政策，但官方文件未给出全省统一到户电价绝对值，请手动输入"
        status = "已核验分时政策"
    else:
        message = "已核验到户电价，测算前仍须按合同或电费单核对"
        status = "已核验"
    payload = {
        "province": key,
        "status": status,
        "usable_as_default": usable,
        "message": message,
        "source_url": item.get("source_url") or "",
        "source_title": item.get("source_title") or "",
        "effective_date": item.get("effective_date"),
        "as_of": item.get("as_of"),
        "note": item.get("note") or "",
        "peaks": item.get("peaks") or [],
        "flats": item.get("flats") or [],
        "valleys": item.get("valleys") or [],
        "deep_valleys": item.get("deep_valleys") or [],
        "windows_note": item.get("windows_note") or item.get("windowsNote") or "",
        "period_summary": _period_summary(item) if verified else "",
    }
    if usable:
        payload["peak_price"] = item.get("peak_price")
        payload["flat_price"] = item.get("flat_price")
        payload["valley_price"] = item.get("valley_price")
    if item.get("coal_benchmark_price") is not None and verified:
        payload["coal_benchmark_price"] = item.get("coal_benchmark_price")
        payload["coal_benchmark_note"] = "燃煤发电基准价仅作风电上网电价参考，不是到户电价"
    return payload


def _window_text(windows: list) -> str:
    parts = []
    for window in windows or []:
        if not isinstance(window, dict):
            continue
        start = window.get("start")
        end = window.get("end")
        if start is None or end is None:
            continue
        parts.append(f"{int(start)}:00–{int(end)}:00")
    return "、".join(parts)


def _period_summary(item: dict) -> str:
    note = (item.get("windows_note") or item.get("windowsNote") or "").strip()
    if note:
        return note
    chunks = []
    peaks = _window_text(item.get("peaks") or [])
    flats = _window_text(item.get("flats") or [])
    valleys = _window_text(item.get("valleys") or [])
    deep = _window_text(item.get("deep_valleys") or [])
    if peaks:
        chunks.append(f"峰 {peaks}")
    if flats:
        chunks.append(f"平 {flats}")
    if valleys:
        chunks.append(f"谷 {valleys}")
    if deep:
        chunks.append(f"深谷 {deep}")
    return "；".join(chunks)


def _resource_block(lat: float, lng: float) -> dict:
    nearest = nearest_sample(lat, lng)
    nearest_block = None
    if nearest:
        nearest_block = {
            "province": nearest.get("province") or "",
            "city": nearest.get("city") or "",
            "lat": nearest.get("lat"),
            "lng": nearest.get("lng"),
            "distance_km": nearest.get("distance_km"),
            "source": nearest.get("source") or "",
        }
    try:
        row = lookup(lat, lng)
    except DomesticResourceNotLoaded as exc:
        return {
            "available": False,
            "message": str(exc) or "该坐标附近没有已加载的国内资源样本",
            "source": "",
            "updated_at": RESOURCE_UPDATED,
            "survey": False,
            "survey_note": "参考级数据，非现场勘测",
            "nearest_sample": nearest_block,
        }
    monthly_ghi = [round(float(v), 1) for v in (row.get("monthly_ghi") or [])]
    monthly_wind = [round(float(v), 2) for v in (row.get("monthly_wind_100m") or [])]
    return {
        "available": True,
        "station_province": row.get("station_province") or "",
        "station_city": row.get("station_city") or "",
        "ghi_annual": round(float(row["ghi_annual"]), 1),
        "ghi_unit": "千瓦时/平方米·年",
        "monthly_ghi": monthly_ghi,
        "mean_wind_100m": round(float(row["mean_wind_100m"]), 2),
        "wind_unit": "米/秒",
        "monthly_wind_100m": monthly_wind,
        "source": row.get("data_source") or "国内省级离线样本",
        "license_note": row.get("license_note") or "",
        "station_note": row.get("station_note") or "",
        "updated_at": RESOURCE_UPDATED,
        "survey": False,
        "survey_note": "参考级数据，非现场勘测。以上为公开气候态或离线样本参考值，不是现场测风或地面辐照勘测结果",
        "nearest_sample": nearest_block,
    }


def assess_site(
    lat: float,
    lng: float,
    *,
    province: str | None = None,
    city: str | None = None,
    name: str | None = None,
) -> dict:
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise ValueError("经纬度超出范围")
    resource = _resource_block(lat, lng)
    resolved_province = _normalize_province(province) or _normalize_province(resource.get("station_province"))
    resolved_city = (city or "").strip() or str(resource.get("station_city") or "")
    admin_source = "用户填写或地图逆地理编码" if (province or city) else (
        "邻近省级离线样本匹配，不是测绘院行政区划成果" if resource.get("available") else "未能解析省市"
    )
    tariff = tariff_reference(resolved_province)
    return {
        "disclaimer": DISCLAIMER,
        "kind": "选址辅助初评",
        "location": {
            "name": (name or "").strip(),
            "lat": round(float(lat), 6),
            "lng": round(float(lng), 6),
            "province": resolved_province,
            "city": resolved_city,
            "admin_source": admin_source,
        },
        "resource": resource,
        "grid_tariff": tariff,
        "grid_connection": {
            "available": False,
            "message": NO_COMPLIANT_SOURCE,
        },
        "land_use": {
            "available": False,
            "message": NO_COMPLIANT_SOURCE,
        },
        "field_survey": {
            "available": False,
            "message": "本次初评不含现场勘测数值，不得当作测风塔、辐照仪或并网批复结论",
        },
    }


def assess_sites(points: list[dict]) -> dict:
    if not points:
        raise ValueError("请至少提供一个选点")
    if len(points) > 10:
        raise ValueError("一次最多对比 10 个选点")
    items = [
        assess_site(
            float(point["lat"]),
            float(point["lng"]),
            province=point.get("province"),
            city=point.get("city"),
            name=point.get("name"),
        )
        for point in points
    ]
    return {"disclaimer": DISCLAIMER, "kind": "多点选址辅助初评", "items": items}
