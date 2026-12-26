"""国内地图瓦片。未配置密钥时关闭。不使用 OpenStreetMap。"""
from __future__ import annotations

OSM_MARKERS = ("openstreetmap.org", "tile.openstreetmap")


def tile_scheme(provider: str) -> dict:
    """腾讯栅格瓦片是 TMS（Y 轴原点在南），天地图和高德是 XYZ。"""
    tms = provider == "tencent"
    return {"scheme": "tms" if tms else "xyz", "tms": tms}


def map_tiles(settings=None) -> dict:
    from app.config import settings as default_settings

    cfg = settings or default_settings
    if (getattr(cfg, "APP_EDITION", "") or "").lower() != "cn":
        return {"enabled": False, "reason": "not-cn", "provider": ""}
    url = (getattr(cfg, "MAP_TILE_URL", "") or "").lower()
    if any(marker in url for marker in OSM_MARKERS):
        return {"enabled": False, "reason": "osm-blocked", "provider": "disabled"}
    provider = (getattr(cfg, "MAP_TILE_PROVIDER", "") or "").strip().lower()
    if provider in {"tianditu", "天地图"}:
        if not (getattr(cfg, "TIANDITU_KEY", None) or "").strip():
            return {"enabled": False, "reason": "key-unset", "provider": "tianditu"}
        return {
            "enabled": True,
            "provider": "tianditu",
            "template": "https://t{s}.tianditu.gov.cn/vec_w/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=vec&STYLE=default&TILEMATRIXSET=w&FORMAT=tiles&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}&tk={key}",
            **tile_scheme("tianditu"),
        }
    if provider in {"amap", "gaode", "高德"}:
        if not (getattr(cfg, "GAODE_MAP_KEY", None) or "").strip():
            return {"enabled": False, "reason": "key-unset", "provider": "amap"}
        return {
            "enabled": True,
            "provider": "amap",
            "template": "https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}",
            **tile_scheme("amap"),
        }
    # 未指定时国内版默认腾讯。密钥不写入 template。
    if not (getattr(cfg, "TENCENT_MAP_KEY", None) or "").strip():
        return {"enabled": False, "reason": "key-unset", "provider": "tencent"}
    return {
        "enabled": True,
        "provider": "tencent",
        "template": "https://rt{s}.map.gtimg.com/tile?z={z}&x={x}&y={y}&styleid=1&scene=0&version=247",
        **tile_scheme("tencent"),
    }


def public_map_status(settings=None) -> dict:
    """给客户端的底图状态。密钥只留在服务端，审图号空着就写未配置。"""
    from app.config import settings as default_settings

    cfg = settings or default_settings
    raw = map_tiles(cfg)
    approval = (getattr(cfg, "MAP_APPROVAL_NO", None) or "").strip()
    secrets = [
        getattr(cfg, name, None)
        for name in ("TENCENT_MAP_KEY", "TENCENT_MAP_SK", "TIANDITU_KEY", "GAODE_MAP_KEY")
    ]
    body = {
        "enabled": bool(raw.get("enabled")),
        "provider": raw.get("provider") or "",
        "reason": raw.get("reason") or "",
        "approval_no": approval,
        "approval_label": f"审图号 {approval}" if approval else "审图号未配置",
    }
    template = raw.get("template") or ""
    if body["enabled"] and template:
        for secret in secrets:
            text = (secret or "").strip()
            if text and text in template:
                template = template.replace(text, "")
        body["template"] = template
        scheme = raw.get("scheme") or tile_scheme(str(raw.get("provider") or ""))["scheme"]
        body["scheme"] = scheme
        body["tms"] = bool(raw["tms"]) if "tms" in raw else scheme == "tms"
    return body
