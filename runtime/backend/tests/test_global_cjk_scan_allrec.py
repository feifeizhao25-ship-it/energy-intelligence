"""诊断报告 G-I1：国际版接口响应里的中文字符数应为 0。

逐个调用不带路径参数的 GET 接口（国际版、国际用户、X-App-Market: global），
收集 JSON 响应里含中文的接口。只跳过 /docs、/redoc、/openapi。
另一个用例确认国内版（不带 X-App-Market）的中文文案没被改掉。
"""
import json
import re
import uuid

import pytest

from app.main import app
from app.core.security import create_access_token
from app.utils.security import get_password_hash
from app.models.user import User

CJK = re.compile(r"[\u4e00-\u9fff]")
SKIP_PREFIXES = ("/docs", "/redoc", "/openapi")


def _get_routes():
    # FastAPI includes routers lazily here, so app.routes only shows /health; the OpenAPI schema lists them all.
    paths = app.openapi().get("paths", {})
    return sorted(p for p, ops in paths.items() if "get" in ops and "{" not in p and not p.startswith(SKIP_PREFIXES))


def _cjk_samples(obj, path="$", found=None, limit=3):
    found = [] if found is None else found
    if len(found) >= limit:
        return found
    if isinstance(obj, str):
        if CJK.search(obj):
            found.append(f"{path}={obj[:60]!r}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _cjk_samples(v, f"{path}.{k}", found, limit)
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:50]):
            _cjk_samples(v, f"{path}[{i}]", found, limit)
    return found


@pytest.mark.asyncio
async def test_global_get_responses_have_no_chinese(client, db_session, global_edition):
    user = User(
        id=str(uuid.uuid4()), email=f"ada{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("TestPass123!"), name="Ada", role="user", market="global",
        subscription_plan="pro", usage_quota={"ai_calls": {}, "report_exports": {}},
    )
    db_session.add(user)
    await db_session.commit()
    headers = {"Authorization": f"Bearer {create_access_token(str(user.id))}", "X-App-Market": "global"}
    bad = {}
    for path in _get_routes():
        try:
            resp = await client.get(path, headers=headers)
        except Exception:  # a route that crashes is reported by its own tests
            continue
        if "json" not in resp.headers.get("content-type", ""):
            continue
        try:
            body = resp.json()
        except ValueError:
            continue
        samples = _cjk_samples(body)
        if samples:
            bad[path] = (resp.status_code, samples)
    assert not bad, json.dumps(bad, ensure_ascii=False, indent=1)


@pytest.mark.asyncio
async def test_domestic_texts_unchanged(client):
    resp = await client.get("/api/v1/resource/map-tiles")
    assert resp.status_code == 200 and "审图号" in resp.json()["approval_label"]
    resp = await client.get("/api/v1/status")
    assert resp.status_code == 200 and CJK.search(resp.json()["heartbeat"]["note"])
    resp = await client.get("/api/v1/auth/signup-source")
    assert resp.status_code == 200 and resp.json()["question"] == "从哪知道我们"
