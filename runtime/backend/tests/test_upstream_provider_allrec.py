"""诊断报告 U-05：经 OpenRouter 的回答，元数据如实记录网关与上游服务商。"""
import asyncio
from types import SimpleNamespace

import pytest

from app.services import ai_service as svc


def _resp(model, provider=None):
    r = SimpleNamespace(
        model=model,
        choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content="ok"))],
        usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2),
    )
    if provider is not None:
        r.provider = provider
    return r


class _Client:
    def __init__(self, resp):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self._r = resp

    async def _create(self, **kw):
        return self._r


@pytest.fixture
def service(monkeypatch):
    s = svc.AIAssistant.__new__(svc.AIAssistant)
    s.openrouter_failures = 0
    s.openrouter_open_until = 0.0
    import app.services.model_cost_cap as cap
    monkeypatch.setattr(cap, "reserve_model_call", lambda *a, **k: None)
    monkeypatch.setattr(cap, "release_model_call", lambda *a, **k: None)
    return s


def _run(service, monkeypatch, resp, provider="openrouter"):
    monkeypatch.setattr(service, "_provider", lambda market: (_Client(resp), provider, "deepseek/deepseek-chat", {"models": []} if provider == "openrouter" else None))
    monkeypatch.setattr(service, "_max_tokens", lambda: 100, raising=False)
    return asyncio.run(service.chat_openai_with_metadata("q", "sys", market="global" if provider == "openrouter" else "cn"))["metadata"]


def test_openrouter_response_provider_field_is_recorded(service, monkeypatch):
    md = _run(service, monkeypatch, _resp("deepseek/deepseek-chat-v3", provider="DeepSeek"))
    assert md["provider"] == "deepseek"
    assert md["gateway"] == "openrouter"
    assert md["upstream_provider"] == "deepseek"
    assert md["requested_model"] == "deepseek/deepseek-chat"


def test_openrouter_without_provider_field_uses_model_vendor(service, monkeypatch):
    md = _run(service, monkeypatch, _resp("google/gemini-2.5-flash"))
    assert (md["provider"], md["gateway"], md["upstream_provider"]) == ("google", "openrouter", "google")


def test_openrouter_unknown_upstream_stays_honest(service, monkeypatch):
    md = _run(service, monkeypatch, _resp("some-model"))
    assert (md["provider"], md["gateway"], md["upstream_provider"]) == ("openrouter", "openrouter", None)


def test_direct_provider_has_no_gateway(service, monkeypatch):
    md = _run(service, monkeypatch, _resp("deepseek-chat"), provider="deepseek")
    assert (md["provider"], md["gateway"], md["upstream_provider"]) == ("deepseek", None, "deepseek")
