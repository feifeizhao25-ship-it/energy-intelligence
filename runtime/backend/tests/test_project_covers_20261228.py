"""Project list/detail expose subtype-specific covers for CN/EN enums."""
import uuid

import pytest

from app.core.security import create_access_token
from app.models.user import User
from app.services.project_covers import classify_project
from app.utils.security import get_password_hash


CASES = [
    ("地面光伏一期", "solar_pv", "solar_ground", "energy_project_solar_ground.jpg"),
    ("盐城水面光伏", "floating solar", "solar_floating", "energy_project_solar_floating.jpg"),
    ("如东海上风电", "Offshore Wind", "wind_offshore", "energy_project_wind_offshore.jpg"),
    ("张北山地风电", "wind", "wind_ridge", "energy_project_wind_ridge.jpg"),
    ("独立储能电站", "storage", "storage_racks", "energy_project_storage_racks.jpg"),
    ("园区工商业储能", "工商业储能", "storage_commercial", "energy_project_storage_commercial.jpg"),
    ("风光互补示范", "hybrid", "hybrid", "energy_project_hybrid.jpg"),
    ("海岛微电网", "微电网", "hybrid_microgrid", "energy_project_hybrid_microgrid.jpg"),
]


def test_classify_eight_subtypes_cn_and_en():
    for name, technology, subtype, cover in CASES:
        got = classify_project(technology, name=name)
        assert got["subtype"] == subtype, (name, technology, got)
        assert got["cover_image"] == cover


def test_chinese_family_enums_do_not_collapse_to_one_default():
    assert classify_project("光伏")["cover_image"] == "energy_project_solar_ground.jpg"
    assert classify_project("风电")["cover_image"] == "energy_project_wind_ridge.jpg"
    assert classify_project("储能")["cover_image"] == "energy_project_storage_racks.jpg"
    assert classify_project("充电桩")["cover_image"] is None
    assert classify_project("氢能")["cover_image"] is None


async def _user(db_session):
    user = User(
        id=str(uuid.uuid4()),
        phone=f"139{uuid.uuid4().hex[:8]}",
        password_hash=get_password_hash("TestPass123!"),
        name="封面用户",
        role="user",
        market="cn",
        subscription_plan="pro",
        usage_quota={"ai_calls": {}, "report_exports": {}},
    )
    db_session.add(user)
    await db_session.commit()
    return user, {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


@pytest.mark.asyncio
async def test_project_list_and_detail_return_matching_covers(client, db_session):
    _, headers = await _user(db_session)
    created = []
    for name, technology, subtype, cover in CASES:
        resp = await client.post(
            "/api/v1/projects",
            headers=headers,
            json={
                "name": name,
                "technology": technology,
                "capacity_kw": 1000,
                "location": {"latitude": 33.3, "longitude": 120.1, "address": "江苏省盐城市"},
            },
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()["data"]
        assert body["subtype"] == subtype
        assert body["cover_image"] == cover
        created.append(body["id"])

    listed = (await client.get("/api/v1/projects", headers=headers)).json()["data"]
    by_id = {row["id"]: row for row in listed}
    for project_id, (_, _, subtype, cover) in zip(created, CASES):
        assert by_id[project_id]["subtype"] == subtype
        assert by_id[project_id]["cover_image"] == cover
        detail = (await client.get(f"/api/v1/projects/{project_id}", headers=headers)).json()["data"]
        assert detail["cover_image"] == cover
        assert detail["subtype"] == subtype
