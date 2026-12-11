"""产品级和用户级的模型日费用上限。

金额只从环境变量读。没配置上限时不编造预算，也不拦截（默认关闭）。
配置了上限但没配置单次费用时，拒绝调用。国内按北京时间换日，国际版按 UTC。
错误体统一为 {"error": 错误码, "message": 用户文案}：
  DAILY_COST_CAP_REACHED（429）、COST_NOT_CONFIGURED（429）、INVALID_COST_CONFIG（500）。
"""

from __future__ import annotations

import os
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException

_spent: dict[tuple[str, str], float] = {}


def reset_ledger() -> None:
    _spent.clear()


def _money(name: str) -> float | None:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=_invalid()) from exc
    if value < 0:
        raise HTTPException(status_code=500, detail=_invalid())
    return value


def _invalid() -> dict:
    return {"error": "INVALID_COST_CONFIG", "message": "模型费用上限配置无效。"}


def _keys(market: str) -> tuple[str, str, str, str]:
    if market == "global":
        return (
            "MODEL_DAILY_COST_CAP_USD",
            "MODEL_USER_DAILY_COST_CAP_USD",
            "MODEL_ASSUMED_COST_PER_CALL_USD",
            "UTC",
        )
    return (
        "MODEL_DAILY_COST_CAP_CNY",
        "MODEL_USER_DAILY_COST_CAP_CNY",
        "MODEL_ASSUMED_COST_PER_CALL_CNY",
        "Asia/Shanghai",
    )


def _detail(market: str, kind: str) -> dict:
    code = "COST_NOT_CONFIGURED" if kind == "config" else "DAILY_COST_CAP_REACHED"
    if market == "global":
        if kind == "config":
            message = "A per-call model cost is not configured, so the call was stopped."
        else:
            message = "The daily model cost limit has been reached."
    elif kind == "config":
        message = "模型单次费用未配置，已停止调用。"
    else:
        message = "今日模型费用已达上限，请明天再试。"
    return {"error": code, "message": message}


def reserve_model_call(market: str, user_id: str | None = None) -> float | None:
    market = "global" if market == "global" else "cn"
    product_key, user_key, call_key, zone_name = _keys(market)
    product_cap = _money(product_key)
    user_cap = _money(user_key)
    if product_cap is None and user_cap is None:
        return None
    per_call = _money(call_key)
    if per_call is None:
        raise HTTPException(status_code=429, detail=_detail(market, "config"))
    day = datetime.now(ZoneInfo(zone_name)).date().isoformat()
    product_slot = (day, f"product:{market}")
    user_slot = (day, f"user:{market}:{user_id}") if user_id else None
    if product_cap is not None and _spent.get(product_slot, 0.0) + per_call > product_cap + 1e-9:
        raise HTTPException(status_code=429, detail=_detail(market, "cap"))
    if user_slot is not None and user_cap is not None and _spent.get(user_slot, 0.0) + per_call > user_cap + 1e-9:
        raise HTTPException(status_code=429, detail=_detail(market, "cap"))
    if product_cap is not None:
        _spent[product_slot] = _spent.get(product_slot, 0.0) + per_call
    if user_slot is not None and user_cap is not None:
        _spent[user_slot] = _spent.get(user_slot, 0.0) + per_call
    return per_call


def release_model_call(market: str, user_id: str | None, amount: float | None) -> None:
    if not amount:
        return
    market = "global" if market == "global" else "cn"
    _, _, _, zone_name = _keys(market)
    day = datetime.now(ZoneInfo(zone_name)).date().isoformat()
    product_slot = (day, f"product:{market}")
    if product_slot in _spent:
        _spent[product_slot] = max(0.0, _spent[product_slot] - amount)
    if user_id:
        user_slot = (day, f"user:{market}:{user_id}")
        if user_slot in _spent:
            _spent[user_slot] = max(0.0, _spent[user_slot] - amount)
