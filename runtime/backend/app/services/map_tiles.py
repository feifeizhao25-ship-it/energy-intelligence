"""国内地图瓦片。未配置密钥时关闭。不使用 OpenStreetMap。"""
from __future__ import annotations

import json
import os
from pathlib import Path

OSM_MARKERS = ("openstreetmap.org", "tile.openstreetmap")


def _default_map_config_path() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "map_config.json"


def approval_from_config_file(path: str | os.PathLike | None = None) -> str:
    """从配置文件读审图号。文件不存在、损坏或字段为空时返回空串，不编造编号。"""
    target = Path(path) if path else _default_map_config_path()
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        return ""
    if not isinstance(payload, dict):
        return ""
    return str(payload.get("approval_no") or payload.get("MAP_APPROVAL_NO") or "").strip()


def resolve_map_approval_no(settings=None) -> str:
    """审图号读取顺序：环境变量、Settings、配置文件。任何一步有正式编号即采用。"""
    env = (os.environ.get("MAP_APPROVAL_NO") or "").strip()
    if env:
        return env
    cfg_value = ""
    config_file = ""
    if settings is not None:
        cfg_value = (getattr(settings, "MAP_APPROVAL_NO", None) or "").strip()
        config_file = (getattr(settings, "MAP_CONFIG_FILE", None) or "").strip()
    if cfg_value:
        return cfg_value
    file_env = (os.environ.get("MAP_CONFIG_FILE") or config_file).strip()
    return approval_from_config_file(file_env or None)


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
    approval = resolve_map_approval_no(cfg)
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
