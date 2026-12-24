"""省级分时电价查询。只返回已入库且带来源的条目，不编造默认电价。"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from app.services.electricity_prices import connect, list_policies, load_seed_into_db, query_policy

router = APIRouter()

_DEFAULT_DB = Path(__file__).resolve().parents[3] / "data" / "electricity_prices.sqlite"
_DB = Path(os.environ.get("NENGJIAN_PRICE_DB") or _DEFAULT_DB)


def _conn():
    _DB.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(_DB)
    load_seed_into_db(conn)
    return conn


@router.get("/electricity-prices")
async def list_electricity_prices(province: str | None = Query(default=None)):
    conn = _conn()
    try:
        if not province:
            rows = list_policies(conn)
            return {"success": True, "loaded": bool(rows), "rows": rows}
        item = query_policy(conn, province.replace("省", "").replace("市", ""))
        if not item:
            raise HTTPException(status_code=404, detail="暂无该省数据，请手动填写电价或选择参考省份")
        if not item.get("usable_as_default"):
            item["message"] = "该省暂无已核验默认电价，请手动输入峰谷电价，或选择有已核验电价的参考省份"
        return {"success": True, "data": item}
    finally:
        conn.close()
