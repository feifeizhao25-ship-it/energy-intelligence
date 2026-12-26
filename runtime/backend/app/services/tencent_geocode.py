"""腾讯位置服务代理。密钥只从环境变量读取，不写入响应、日志或客户端。"""
from __future__ import annotations

import hashlib
from typing import Any
from urllib.parse import urlencode

import httpx

from app.services.gcj02 import gcj02_to_wgs84, wgs84_to_gcj02

TENCENT_HOST = "https://apis.map.qq.com"
NO_RESULT = {347, 348}
QUOTA = {120, 121}


class TencentGeocodeError(Exception):
    def __init__(self, message: str, code: str, http_status: int):
        super().__init__(message)
        self.message = message
        self.code = code
        self.http_status = http_status


def _credentials(settings=None) -> tuple[str, str]:
    from app.config import settings as default_settings

    cfg = settings or default_settings
    key = (getattr(cfg, "TENCENT_MAP_KEY", None) or "").strip()
    if not key:
        raise TencentGeocodeError("位置服务未配置", "key_missing", 503)
    sk = (getattr(cfg, "TENCENT_MAP_SK", None) or "").strip()
    return key, sk


def tencent_signature(path: str, params: dict[str, str], sk: str) -> str:
    raw = "&".join(f"{name}={params[name]}" for name in sorted(params))
    return hashlib.md5(f"{path}?{raw}{sk}".encode("utf-8"), usedforsecurity=False).hexdigest()


def tencent_url(path: str, params: dict[str, str], key: str, sk: str) -> str:
    all_params = {**params, "key": key}
    query = urlencode(sorted(all_params.items()))
    if sk:
        query = f"{query}&sig={tencent_signature(path, all_params, sk)}"
    return f"{TENCENT_HOST}{path}?{query}"


async def _request(path: str, params: dict[str, str], settings=None) -> dict[str, Any]:
    key, sk = _credentials(settings)
    url = tencent_url(path, params, key, sk)
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(url, headers={"x-legacy-url-decode": "no"})
    except httpx.HTTPError as exc:
        raise TencentGeocodeError("位置服务请求失败", "upstream", 503) from exc
    if response.status_code >= 400:
        raise TencentGeocodeError("位置服务请求失败", "upstream", 503)
    payload = response.json()
    status = int(payload.get("status") or 0)
    if status != 0:
        if status in NO_RESULT:
            raise TencentGeocodeError("未找到该地点", "not_found", 404)
        if status in QUOTA:
            raise TencentGeocodeError("位置服务调用太频繁或今日额度已用完，请稍后再试", "quota", 503)
        raise TencentGeocodeError("位置服务返回错误", "upstream", 503)
    return payload if isinstance(payload, dict) else {}


def _as_record(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _wgs_from_gcj_location(location: Any) -> tuple[float, float] | None:
    record = _as_record(location)
    try:
        lat = float(record.get("lat"))
        lng = float(record.get("lng"))
    except (TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    return gcj02_to_wgs84(lat, lng)


async def geocode_address(address: str, settings=None) -> dict[str, Any]:
    query = (address or "").strip()
    if not query:
        raise TencentGeocodeError("请提供地址", "not_found", 400)
    payload = await _request("/ws/geocoder/v1", {"address": query}, settings)
    result = _as_record(payload.get("result"))
    parts = _as_record(result.get("address_components"))
    wgs = _wgs_from_gcj_location(result.get("location"))
    if wgs is None:
        raise TencentGeocodeError("未找到该地点", "not_found", 404)
    formatted = "".join(
        part for part in (
            _text(parts.get("province")),
            _text(parts.get("city")),
            _text(parts.get("district")),
            _text(parts.get("street")),
            _text(parts.get("street_number")),
        ) if part
    ) or _text(result.get("title")) or query
    return {
        "lat": round(wgs[0], 6),
        "lng": round(wgs[1], 6),
        "name": formatted,
        "province": _text(parts.get("province")),
        "city": _text(parts.get("city")),
        "district": _text(parts.get("district")),
        "provider": "腾讯地图",
    }


async def reverse_geocode(lat: float, lng: float, settings=None) -> dict[str, Any]:
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise TencentGeocodeError("经纬度超出范围", "not_found", 400)
    gcj_lat, gcj_lng = wgs84_to_gcj02(lat, lng)
    payload = await _request(
        "/ws/geocoder/v1",
        {"location": f"{gcj_lat:.6f},{gcj_lng:.6f}", "get_poi": "0"},
        settings,
    )
    result = _as_record(payload.get("result"))
    parts = _as_record(result.get("address_component") or result.get("address_components"))
    ad = _as_record(result.get("ad_info"))
    return {
        "lat": round(float(lat), 6),
        "lng": round(float(lng), 6),
        "name": _text(result.get("address")),
        "province": _text(parts.get("province")) or _text(ad.get("province")),
        "city": _text(parts.get("city")) or _text(ad.get("city")),
        "district": _text(parts.get("district")) or _text(ad.get("district")),
        "provider": "腾讯地图",
    }
