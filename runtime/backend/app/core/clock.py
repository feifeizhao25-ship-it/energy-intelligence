"""可注入的服务端时钟（诊断报告 P1-13c，仅测试用，默认关闭）。

额度按天/按月重置、政策是否现行，都按「今天」算。端到端测试要模拟跨天、跨月时，
服务端以前只认真实时间。打开下面两个环境变量后，服务端改用指定时间：

- TEST_CLOCK_ENABLED=1
- TEST_CLOCK_NOW=2030-01-02T08:00:00Z（ISO 时间；不带时区按 UTC）

ENVIRONMENT=production 时一律忽略，始终用真实时间。
"""
from __future__ import annotations

import os
from datetime import date, datetime, timezone


def _fake_now() -> datetime | None:
    if os.environ.get("TEST_CLOCK_ENABLED", "").strip().lower() not in {"1", "true", "yes"}:
        return None
    if os.environ.get("ENVIRONMENT", "").strip().lower() == "production":
        return None
    raw = os.environ.get("TEST_CLOCK_NOW", "").strip()
    if not raw:
        return None
    try:
        value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def now_utc() -> datetime:
    return _fake_now() or datetime.now(timezone.utc)


def fake_today() -> date | None:
    """打开测试时钟时返回指定日期，否则 None（调用方用自己的 date.today()）。"""
    fake = _fake_now()
    return fake.date() if fake else None


def today() -> date:
    return fake_today() or date.today()
