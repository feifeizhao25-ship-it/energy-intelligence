"""诊断报告 P1-13c：额度重置、政策回看要能跟测试时钟走（默认关闭，生产环境忽略）。"""
from datetime import date, timedelta

from app.core import subscription
from app.services.rag_service import RAGService


def _policy(until: str) -> dict:
    today = date.today().isoformat()
    return {
        "source_id": "clock-policy", "type": "policy", "lang": "cn", "title": "测试时钟 光伏补贴政策",
        "authors": "省发展改革委", "version": "测试", "published_at": "2025-06-01", "publish_date": "2025-06-01",
        "locator": "第一条", "content": "分布式 光伏 补贴 政策 文号", "year": 2025, "last_verified_at": today,
        "source_url": "https://example.gov/policy", "source_org": "省发展改革委", "license_note": "政府公开信息",
        "verify_interval_days": 90, "status": "现行", "valid_until": until, "expiry_date": None, "superseded_by": None,
    }


def _clock(monkeypatch, now: str, enabled: str = "1", env: str = "test"):
    monkeypatch.setenv("TEST_CLOCK_ENABLED", enabled)
    monkeypatch.setenv("TEST_CLOCK_NOW", now)
    monkeypatch.setenv("ENVIRONMENT", env)


def test_quota_period_keys_follow_the_test_clock(monkeypatch):
    _clock(monkeypatch, "2030-01-02T08:00:00Z")
    assert subscription.report_month_key() == "monthly_2030-01"


def test_test_clock_is_off_by_default_and_ignored_in_production(monkeypatch):
    real = f"monthly_{date.today().strftime('%Y-%m')}"
    monkeypatch.delenv("TEST_CLOCK_ENABLED", raising=False)
    monkeypatch.setenv("TEST_CLOCK_NOW", "2030-01-02T08:00:00Z")
    assert subscription.report_month_key() == real
    _clock(monkeypatch, "2030-01-02T08:00:00Z", env="production")
    assert subscription.report_month_key() == real


def test_policy_lookback_follows_the_test_clock(monkeypatch):
    doc = _policy((date.today() + timedelta(days=200)).isoformat())
    assert [h.source_id for h in RAGService(corpus=[doc]).search("光伏 补贴 政策", market="cn").hits] == ["clock-policy"]
    _clock(monkeypatch, "2030-01-02T08:00:00Z")  # 测试时钟拨到有效期之后
    assert RAGService(corpus=[doc]).search("光伏 补贴 政策", market="cn").hits == []
