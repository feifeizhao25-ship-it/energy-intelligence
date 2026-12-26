"""任务包 B：资源图层、选址初评增强、地点搜索代理。"""
import json
import uuid

import pytest
from sqlalchemy import select

from app.models.database import Project
from app.services.domestic_resource import nearest_sample, resource_layer_points
from app.services.gcj02 import gcj02_to_wgs84, wgs84_to_gcj02
from app.services.site_assessment import NO_COMPLIANT_SOURCE, assess_site
from app.services.tencent_geocode import tencent_signature, tencent_url


def test_resource_layers_use_offline_samples_and_label_survey():
    body = resource_layer_points()
    assert body["survey"] is False
    assert "非现场勘测" in body["survey_note"]
    assert "NASA POWER" in body["source"]
    assert len(body["points"]) >= 31
    beijing = next(point for point in body["points"] if point["province"] == "北京")
    assert beijing["ghi_annual"] > 0
    assert beijing["mean_wind_100m"] > 0
    assert body["grid_connection"]["message"] == "暂无合规数据源"
    assert body["land_use"]["message"] == "暂无合规数据源"
    dumped = json.dumps(body)
    assert "TENCENT_MAP_KEY" not in dumped
    assert "secret" not in dumped.lower()


def test_site_assessment_adds_distance_monthly_wind_tariff_and_missing_grid():
    result = assess_site(32.06, 118.79, province="江苏", city="南京")
    resource = result["resource"]
    assert resource["available"] is True
    assert resource["nearest_sample"]["distance_km"] >= 0
    assert len(resource["monthly_ghi"]) == 12
    assert len(resource["monthly_wind_100m"]) == 12
    assert "非现场勘测" in resource["survey_note"]
    assert result["grid_connection"]["message"] == NO_COMPLIANT_SOURCE
    assert result["land_use"]["message"] == NO_COMPLIANT_SOURCE
    tariff = result["grid_tariff"]
    assert tariff["source_url"].startswith("http")
    assert tariff["period_summary"]
    nearest = nearest_sample(32.06, 118.79)
    assert nearest is not None
    assert nearest["city"]


def test_gcj_roundtrip_stays_near_original_in_nanjing():
    lat, lng = 32.0603, 118.7969
    gcj_lat, gcj_lng = wgs84_to_gcj02(lat, lng)
    back_lat, back_lng = gcj02_to_wgs84(gcj_lat, gcj_lng)
    assert abs(back_lat - lat) < 0.0001
    assert abs(back_lng - lng) < 0.0001
    assert (gcj_lat, gcj_lng) != (lat, lng)


def test_tencent_url_keeps_key_out_of_unsigned_query_order_and_signs_when_sk_set():
    url = tencent_url("/ws/geocoder/v1", {"address": "南京"}, "map-key", "")
    assert "key=map-key" in url
    signed = tencent_url("/ws/geocoder/v1", {"address": "南京"}, "map-key", "map-sk")
    assert "sig=" in signed
    assert tencent_signature("/ws/geocoder/v1", {"address": "南京", "key": "map-key"}, "map-sk")


@pytest.mark.asyncio
async def test_layers_route_is_public_and_hides_keys(client):
    response = await client.get("/api/v1/resource/layers")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["points"]
    assert "非现场勘测" in body["survey_note"]
    assert "TENCENT" not in response.text


@pytest.mark.asyncio
async def test_geocode_requires_login_and_does_not_echo_key(client, auth_headers, monkeypatch):
    denied = await client.get("/api/v1/resource/geocode", params={"address": "南京"})
    assert denied.status_code == 401

    async def fake_geocode(address, settings=None):
        assert address == "南京"
        return {"lat": 32.06, "lng": 118.79, "name": "江苏省南京市", "province": "江苏", "city": "南京", "district": "", "provider": "腾讯地图"}

    monkeypatch.setattr("app.api.v1.resource.geocode_address", fake_geocode)
    ok = await client.get("/api/v1/resource/geocode", params={"address": "南京"}, headers=auth_headers)
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["lat"] == 32.06
    assert "key" not in json.dumps(body).lower()


@pytest.mark.asyncio
async def test_project_markers_skip_missing_coordinates(client, auth_headers, db_session):
    created = await client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={
            "name": "南京光伏电站",
            "technology": "solar",
            "capacity_kw": 10000,
            "location": {"latitude": 32.06, "longitude": 118.79, "address": "南京"},
        },
    )
    assert created.status_code in {200, 201}, created.text
    stored = (await db_session.execute(select(Project).where(Project.name == "南京光伏电站"))).scalar_one()
    db_session.add(Project(
        id=str(uuid.uuid4()),
        user_id=stored.user_id,
        name="未填坐标项目",
        technology="solar",
        location="待定",
        latitude=None,
        longitude=None,
        capacity_mw=5,
        status="draft",
    ))
    db_session.add(Project(
        id=str(uuid.uuid4()),
        user_id=stored.user_id,
        name="零点坐标项目",
        technology="solar",
        location="待定",
        latitude=0,
        longitude=0,
        capacity_mw=5,
        status="draft",
    ))
    await db_session.commit()
    listed = await client.get("/api/v1/resource/project-markers", headers=auth_headers)
    assert listed.status_code == 200, listed.text
    names = [row["name"] for row in listed.json()["markers"]]
    assert "南京光伏电站" in names
    assert "未填坐标项目" not in names
    assert "零点坐标项目" not in names
