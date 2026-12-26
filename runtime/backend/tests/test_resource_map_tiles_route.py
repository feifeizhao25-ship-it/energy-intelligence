"""资源页底图路由：腾讯密钥只来自环境变量，审图号不写死。"""
import json

import pytest

from app.services.map_tiles import map_tiles, public_map_status


class Cfg:
    APP_EDITION = "cn"
    MAP_TILE_PROVIDER = ""
    MAP_TILE_URL = ""
    TIANDITU_KEY = ""
    GAODE_MAP_KEY = ""
    TENCENT_MAP_KEY = ""
    TENCENT_MAP_SK = ""
    MAP_APPROVAL_NO = ""


def test_unset_tencent_key_says_so_and_does_not_invent_an_approval_number():
    body = public_map_status(Cfg())
    assert body["enabled"] is False
    assert body["reason"] == "key-unset"
    assert body["provider"] == "tencent"
    assert body["approval_no"] == ""
    assert body["approval_label"] == "审图号未配置"
    assert "template" not in body


def test_tencent_key_enables_tiles_without_putting_the_key_in_the_body():
    Cfg.TENCENT_MAP_KEY = "tencent-secret-value"
    body = public_map_status(Cfg())
    assert body["enabled"] is True
    assert body["provider"] == "tencent"
    assert "gtimg.com" in body["template"]
    assert "tencent-secret-value" not in json.dumps(body)
    assert "key=" not in body["template"]
    assert body["scheme"] == "tms"
    assert body["tms"] is True
    assert body["approval_label"] == "审图号未配置"
    Cfg.TENCENT_MAP_KEY = ""


def test_approval_number_is_copied_from_config_only():
    Cfg.MAP_APPROVAL_NO = "GS(2099)0001号"
    body = public_map_status(Cfg())
    assert body["approval_no"] == "GS(2099)0001号"
    assert body["approval_label"] == "审图号 GS(2099)0001号"
    Cfg.MAP_APPROVAL_NO = ""


def test_map_tiles_route_is_registered_ahead_of_the_assessment_lookup():
    from app.api.v1.resource import router

    paths = [route.path for route in router.routes]
    assert paths.index("/resource/map-tiles") < paths.index("/resource/{assessment_id}")
    assert paths.index("/resource/layers") < paths.index("/resource/{assessment_id}")
    assert paths.index("/resource/geocode") < paths.index("/resource/{assessment_id}")
    assert paths.index("/resource/project-markers") < paths.index("/resource/{assessment_id}")


@pytest.mark.asyncio
async def test_map_tiles_route_reads_the_env_key_and_hides_it(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "APP_EDITION", "cn")
    monkeypatch.setattr(settings, "MAP_TILE_PROVIDER", "")
    monkeypatch.setattr(settings, "MAP_TILE_URL", "")
    monkeypatch.setattr(settings, "TENCENT_MAP_KEY", "route-secret")
    monkeypatch.setattr(settings, "TENCENT_MAP_SK", "")
    monkeypatch.setattr(settings, "TIANDITU_KEY", "")
    monkeypatch.setattr(settings, "GAODE_MAP_KEY", "")
    monkeypatch.setattr(settings, "MAP_APPROVAL_NO", None)
    response = await client.get("/api/v1/resource/map-tiles")
    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] is True
    assert body["provider"] == "tencent"
    assert body["scheme"] == "tms"
    assert body["tms"] is True
    assert body["approval_label"] == "审图号未配置"
    assert "route-secret" not in response.text


def test_tencent_tiles_declare_tms_and_other_providers_stay_xyz():
    Cfg.TENCENT_MAP_KEY = "tencent-secret-value"
    tencent = public_map_status(Cfg())
    assert tencent["scheme"] == "tms" and tencent["tms"] is True
    Cfg.MAP_TILE_PROVIDER = "tianditu"
    Cfg.TIANDITU_KEY = "tianditu-secret"
    tianditu = public_map_status(Cfg())
    assert tianditu["provider"] == "tianditu"
    assert tianditu["scheme"] == "xyz" and tianditu["tms"] is False
    Cfg.MAP_TILE_PROVIDER = "amap"
    Cfg.GAODE_MAP_KEY = "gaode-secret"
    amap = map_tiles(Cfg())
    assert amap["scheme"] == "xyz" and amap["tms"] is False
    Cfg.TENCENT_MAP_KEY = ""
    Cfg.MAP_TILE_PROVIDER = ""
    Cfg.TIANDITU_KEY = ""
    Cfg.GAODE_MAP_KEY = ""
