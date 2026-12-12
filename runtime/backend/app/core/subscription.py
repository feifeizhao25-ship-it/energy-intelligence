"""
订阅配额管理 — 报告导出配额的校验与扣减。

恢复说明：原文件首尾两个函数（_check_quota / check_report_quota）是残片，
这里按现有函数体的真实行为补齐头部（QuotaExceeded、PLAN_QUOTAS、_get_user）
并补全残片函数。
"""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Project
from app.models.user import User


class QuotaExceeded(Exception):
    """配额耗尽。status_code 供 API 层映射为 429。"""

    status_code = 429

    def __init__(self, quota_type: str, limit: int, current_count: int) -> None:
        self.quota_type = quota_type
        self.limit = limit
        self.current_count = current_count
        super().__init__(
            f"quota exceeded: {quota_type} limit={limit} current={current_count}"
        )


_REGISTRY_PATH = Path(__file__).resolve().parents[2] / "data" / "entitlements.json"
_REGISTRY = json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))
PLAN_QUOTAS = {
    plan_id: dict(tier.get("quotas", {}))
    for plan_id, tier in _REGISTRY.get("tiers", {}).items()
}


def quotas_for_market(market: str) -> dict:
    """Domestic quotas stay on data/entitlements.json.

    EnergyIQ uses data/entitlements_intl.json only after INTL_ENTITLEMENTS_ENABLED=1
    and that file's enabled flag is true, and only when every quota is a number.
    The default is off, so international accounts keep the current counters and
    no USD price or tier name is invented here.
    """
    if market != "global":
        return PLAN_QUOTAS
    from app.services.entitlements_registry import (
        EntitlementsRegistryError,
        intl_registry_is_live,
        load_intl_registry,
    )

    if not intl_registry_is_live():
        return PLAN_QUOTAS
    registry = load_intl_registry()
    quotas = {}
    for plan_id, tier in (registry.get("tiers") or {}).items():
        raw = dict((tier or {}).get("quotas") or {})
        if any(value is None or not isinstance(value, int) for value in raw.values()):
            raise EntitlementsRegistryError(
                "international quotas are not set; refusing to invent numbers"
            )
        quotas[plan_id] = raw
    if "free" not in quotas:
        raise EntitlementsRegistryError("international registry has no free tier quotas")
    return quotas


# 会员权益单一事实源：data/entitlements.json（前端 web/src/lib/entitlements/entitlements.json 为同内容副本）。
# 数值型权益中 -1 一律表示无限。原来这里另写了一份 _PLAN_DETAILS（全能/团队含 xlsx、席位 5/20），
# 与注册表、定价页互相矛盾；现在全部从注册表派生，不再手写。
TIER_ORDER = list(_REGISTRY.get("tier_order", []))  # 在售档位
LEGACY_TIERS = list(_REGISTRY.get("legacy_tiers", []))  # 已停售、仅老用户有效


def _details_from_registry(tier: dict) -> dict:
    return {
        "data_sources": list(tier.get("knowledge", {}).get("data_sources", ["basic"])),
        "export_formats": list(tier.get("export", {}).get("formats", ["pdf"])),
        "team_seats": tier.get("collaboration", {}).get("team_seats", 1),
        "support_level": tier.get("service", {}).get("support_level", "community"),
        "data_retention_days": tier.get("service", {}).get("data_retention_days", 7),
    }


_PLAN_DETAILS = {
    plan_id: _details_from_registry(tier)
    for plan_id, tier in _REGISTRY.get("tiers", {}).items()
}
ENTITLEMENTS = {
    plan_id: {**PLAN_QUOTAS[plan_id], **_PLAN_DETAILS.get(plan_id, {})}
    for plan_id in PLAN_QUOTAS
}


async def _get_user(user_id: str, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise LookupError(f"user not found: {user_id}")
    return user


def _period_usage(user: User, category: str, period_key: str) -> int:
    """Read one counter from the canonical per-user usage document."""
    usage = dict(user.usage_quota or {})
    counters = dict(usage.get(category, {}))
    return int(counters.get(period_key, 0) or 0)


async def _check_quota(
    user: User, category: str, quota_type: str, period_key: str, limit: int
) -> None:
    """Raise QuotaExceeded when the period counter reached the limit (-1 = unlimited)."""
    if limit == -1:
        return
    current_count = _period_usage(user, category, period_key)
    if current_count >= limit:
        raise QuotaExceeded(quota_type, limit, current_count)


async def session_is_postgresql(db: AsyncSession) -> bool:
    """True only when this session is speaking to PostgreSQL.

    AsyncSession.bind is empty until a connection exists, so the dialect has to
    be read from the live connection. Otherwise the row lock is silently skipped
    and two processes can both take the last monthly export.
    """
    connection = await db.connection()
    return connection.dialect.name == "postgresql"


def lock_for_update(stmt, postgres: bool):
    stmt = stmt.execution_options(populate_existing=True)
    if postgres:
        return stmt.with_for_update()
    return stmt


async def assert_report_quota(user_id: str, db: AsyncSession) -> User:
    """Validate report quota without consuming it.

    Generation performs validation first and records usage only after the job
    has been accepted. This prevents invalid projects or failed validation
    requests from consuming a paid entitlement.

    On PostgreSQL the user row stays locked until the caller commits the
    increment, so another process cannot read the same remaining slot.
    """
    stmt = lock_for_update(select(User).where(User.id == user_id), await session_is_postgresql(db))
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if user is None:
        raise LookupError(f"user not found: {user_id}")
    plan = user.plan
    limit = PLAN_QUOTAS.get(plan, PLAN_QUOTAS["free"]).get(
        "report_exports_per_month", 5
    )
    if limit != -1:
        month_key = f"monthly_{datetime.now(timezone.utc).strftime('%Y-%m')}"
        used = _period_usage(user, "report_exports", month_key)
        if used >= limit:
            raise QuotaExceeded("report_exports_per_month", limit, used)
    return user


_REPORT_QUOTA_LOCKS: dict[str, asyncio.Lock] = {}


def report_quota_lock(user_id: str) -> asyncio.Lock:
    """Serialize one user's report-export counter inside this process.

    PostgreSQL row locks are not available on the sqlite test database. The
    route also re-reads the counter inside this lock, so two accepted jobs
    cannot both take the last monthly slot.
    """
    lock = _REPORT_QUOTA_LOCKS.get(user_id)
    if lock is None:
        lock = asyncio.Lock()
        _REPORT_QUOTA_LOCKS[user_id] = lock
    return lock


def report_month_key() -> str:
    return f"monthly_{datetime.now(timezone.utc).strftime('%Y-%m')}"


def report_export_limit(user: User) -> int:
    return PLAN_QUOTAS.get(user.plan, PLAN_QUOTAS["free"]).get(
        "report_exports_per_month", 5
    )


def report_format_included(user: User, fmt: str) -> bool:
    """Project reports follow export.formats only.

    citation_export is the answer-download flag. A free plan already lacks
    docx in export.formats; that is the report rule, not a second gate.
    """
    granted = _plan_entitlements(user).get("export_formats") or []
    return fmt in granted


def _write_report_usage(user: User, used: int) -> None:
    usage = dict(user.usage_quota or {})
    report_usage = dict(usage.get("report_exports", {}))
    report_usage[report_month_key()] = used
    usage["report_exports"] = report_usage
    user.usage_quota = usage


async def consume_report_quota(user: User, db: AsyncSession) -> None:
    """Record one accepted report generation request."""
    limit = report_export_limit(user)
    if limit == -1:
        return
    used = _period_usage(user, "report_exports", report_month_key()) + 1
    _write_report_usage(user, used)
    await db.commit()


async def release_report_quota(user: User, db: AsyncSession) -> None:
    """Return one reserved export. The caller holds report_quota_lock and commits."""
    if report_export_limit(user) == -1:
        return
    used = _period_usage(user, "report_exports", report_month_key())
    if used <= 0:
        return
    _write_report_usage(user, used - 1)


async def check_report_quota(user_id: str, db: AsyncSession) -> None:
    """兼容旧依赖：检查并立即扣减一次报告配额。"""
    user = await assert_report_quota(user_id, db)
    await consume_report_quota(user, db)


async def assert_ai_quota(user_id: str, db: AsyncSession) -> User:
    """校验用户当日 AI 额度，不在模型调用前预扣，避免失败请求消耗会员权益。"""
    user = await _get_user(user_id, db)
    plan = user.plan
    market = "global" if (getattr(user, "market", None) or "cn") == "global" else "cn"
    table = quotas_for_market(market)
    limit = table.get(plan, table["free"])["ai_queries_per_day"]
    day_key = f"daily_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
    await _check_quota(user, "ai_calls", "ai_queries_per_day", day_key, limit)
    return user


async def consume_ai_quota(user: User, db: AsyncSession) -> None:
    """仅在模型成功返回后记录一次 AI 使用。"""
    plan = user.plan
    market = "global" if (getattr(user, "market", None) or "cn") == "global" else "cn"
    table = quotas_for_market(market)
    limit = table.get(plan, table["free"])["ai_queries_per_day"]
    if limit == -1:
        return
    usage = dict(user.usage_quota or {})
    counters = dict(usage.get("ai_calls", {}))
    day_key = f"daily_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
    counters[day_key] = int(counters.get(day_key, 0) or 0) + 1
    usage["ai_calls"] = counters
    user.usage_quota = usage
    await db.commit()


def _plan_entitlements(user: User) -> dict:
    plan = user.plan
    return ENTITLEMENTS.get(plan, ENTITLEMENTS["free"])


def answer_export_offer(user: User) -> dict:
    """PDF follows export.formats. Word also requires citation_export, so a free plan cannot receive it."""
    tier = _REGISTRY.get("tiers", {}).get(user.plan or "free") or _REGISTRY["tiers"]["free"]
    formats = list(tier.get("export", {}).get("formats") or [])
    citation_export = bool(tier.get("export", {}).get("citation_export"))
    return {
        "pdf": "pdf" in formats,
        "docx": "docx" in formats and citation_export,
        "watermark": not citation_export,
    }


def check_numeric_entitlement(user: User, key: str) -> int:
    """返回数值型权益上限；-1 一律表示无限。"""
    value = _plan_entitlements(user).get(key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise KeyError(f"entitlement is not numeric: {key}")
    return value


async def assert_entitlement(
    user: User, feature: str, db: AsyncSession = None
) -> None:
    """校验布尔/枚举类权益，未授权时抛 QuotaExceeded。

    feature 形如 ``"data_sources:premium_weather"``（列表成员，列表含
    ``"all"`` 视为全量授权）或 ``"support_level:dedicated"``（枚举精确
    匹配）。``db`` 预留给未来需要落库/记账的权益，当前不使用。
    """
    key, _, value = feature.partition(":")
    entitlements = _plan_entitlements(user)
    if key and value:
        granted = entitlements.get(key)
        if isinstance(granted, list):
            allowed = "all" in granted or value in granted
        else:
            allowed = granted == value
    else:
        # 无 key 前缀：在所有列表型权益中查找该特性
        allowed = any(
            isinstance(v, list) and ("all" in v or feature in v)
            for v in entitlements.values()
        )
    if not allowed:
        raise QuotaExceeded(f"entitlement:{feature}", 0, 0)


async def assert_project_quota(user_id: str, db: AsyncSession) -> User:
    """校验项目数量配额（max_projects，-1 = 无限），超限抛 QuotaExceeded。"""
    user = await _get_user(user_id, db)
    limit = check_numeric_entitlement(user, "max_projects")
    if limit == -1:
        return user
    result = await db.execute(
        select(func.count(Project.id)).where(Project.user_id == user_id)
    )
    current_count = int(result.scalar_one())
    if current_count >= limit:
        raise QuotaExceeded("max_projects", limit, current_count)
    return user
