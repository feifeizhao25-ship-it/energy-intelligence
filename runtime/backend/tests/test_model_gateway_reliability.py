"""模型网关可靠性：超时、指数退避重试（≥2 次）、统一错误码、如实记录上游、成功才扣额度。

全部用假客户端，不发任何外部请求、不花钱。30% 失败注入用固定随机种子，结果可复现。
"""
import asyncio
import random
from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError, APITimeoutError, AuthenticationError, InternalServerError

from app.config import settings
from app.services import ai_service
from app.services.ai_service import (
    MODEL_UNAVAILABLE,
    PROVIDER_NOT_CONFIGURED,
    PROVIDER_REJECTED,
    AIAssistant,
    ModelGatewayError,
    backoff_seconds,
    model_max_retries,
)

@pytest.fixture(autouse=True)
def _cost_cap_off(monkeypatch):
    """费用上限默认关闭：本文件的用例都在「没配上限」的前提下跑。"""
    from app.services.model_cost_cap import reset_ledger

    for name in ("MODEL_DAILY_COST_CAP_CNY", "MODEL_USER_DAILY_COST_CAP_CNY", "MODEL_ASSUMED_COST_PER_CALL_CNY",
                 "MODEL_DAILY_COST_CAP_USD", "MODEL_USER_DAILY_COST_CAP_USD", "MODEL_ASSUMED_COST_PER_CALL_USD"):
        monkeypatch.delenv(name, raising=False)
    reset_ledger()
    yield
    reset_ledger()


_REQ = httpx.Request("POST", "https://provider.invalid/v1/chat/completions")


def _ok(content="可核验的回答", model="deepseek-chat", provider=None):
    fields = dict(
        model=model,
        choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(prompt_tokens=3, completion_tokens=2, total_tokens=5),
    )
    if provider is not None:
        fields["provider"] = provider
    return SimpleNamespace(**fields)


def _server_error():
    return InternalServerError("upstream 500", response=httpx.Response(500, request=_REQ), body=None)


def _auth_error():
    return AuthenticationError("bad key", response=httpx.Response(401, request=_REQ), body=None)


class FlakyCompletions:
    """按给定失败率随机失败（超时/断连/5xx 轮换），否则返回正常回答。"""

    def __init__(self, failure_rate=0.0, seed=7, script=None):
        self.random = random.Random(seed)
        self.failure_rate = failure_rate
        self.script = list(script or [])
        self.calls = 0

    async def create(self, **kwargs):
        self.calls += 1
        if self.script:
            step = self.script.pop(0)
            if isinstance(step, BaseException):
                raise step
            return step
        if self.random.random() < self.failure_rate:
            kind = self.calls % 3
            if kind == 0:
                raise APITimeoutError(request=_REQ)
            if kind == 1:
                raise APIConnectionError(request=_REQ)
            raise _server_error()
        return _ok()


def _assistant(monkeypatch, completions, *, market="cn"):
    monkeypatch.setattr(settings, "AI_RETRY_BACKOFF_SECONDS", 0.5)
    monkeypatch.setattr(settings, "AI_RETRY_BACKOFF_MAX_SECONDS", 8.0)
    monkeypatch.setattr(settings, "AI_MAX_RETRIES", 3)
    monkeypatch.setattr(settings, "AI_TIMEOUT_SECONDS", 30.0)
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", None)
    assistant = AIAssistant()
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    assistant._sleep = fake_sleep
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    if market == "cn":
        assistant.cn_client, assistant.cn_provider, assistant.cn_model = client, "deepseek", "deepseek-chat"
    else:
        assistant.openai_client = client
    return assistant, sleeps


def test_retry_count_has_a_floor_of_two_and_backoff_is_exponential(monkeypatch):
    monkeypatch.setattr(settings, "AI_MAX_RETRIES", 0)
    assert model_max_retries() == 2
    monkeypatch.setattr(settings, "AI_MAX_RETRIES", 3)
    assert model_max_retries() == 3
    monkeypatch.setattr(settings, "AI_RETRY_BACKOFF_SECONDS", 0.5)
    monkeypatch.setattr(settings, "AI_RETRY_BACKOFF_MAX_SECONDS", 8.0)
    assert [backoff_seconds(n) for n in range(6)] == [0.5, 1.0, 2.0, 4.0, 8.0, 8.0]


@pytest.mark.asyncio
async def test_transient_failures_are_retried_with_exponential_backoff(monkeypatch):
    completions = FlakyCompletions(script=[APITimeoutError(request=_REQ), APIConnectionError(request=_REQ),
                                           _server_error(), _ok("第四次成功")])
    assistant, sleeps = _assistant(monkeypatch, completions)
    result = await assistant.chat_openai_with_metadata("问题", "系统", market="cn")
    assert result["content"] == "第四次成功"
    assert result["metadata"]["attempts"] == 4
    assert completions.calls == 4
    assert sleeps == [0.5, 1.0, 2.0]


@pytest.mark.asyncio
async def test_exhausted_retries_raise_model_unavailable(monkeypatch):
    completions = FlakyCompletions(failure_rate=1.0)
    assistant, sleeps = _assistant(monkeypatch, completions)
    with pytest.raises(ModelGatewayError) as caught:
        await assistant.chat_openai_with_metadata("问题", "系统", market="cn")
    assert caught.value.code == MODEL_UNAVAILABLE
    assert caught.value.attempts == 4
    assert completions.calls == 4
    assert sleeps == [0.5, 1.0, 2.0]


@pytest.mark.asyncio
async def test_rejected_requests_are_not_retried(monkeypatch):
    completions = FlakyCompletions(script=[_auth_error(), _ok()])
    assistant, sleeps = _assistant(monkeypatch, completions)
    with pytest.raises(ModelGatewayError) as caught:
        await assistant.chat_openai_with_metadata("问题", "系统", market="cn")
    assert caught.value.code == PROVIDER_REJECTED
    assert completions.calls == 1
    assert sleeps == []


@pytest.mark.asyncio
async def test_empty_content_is_retried_then_succeeds(monkeypatch):
    completions = FlakyCompletions(script=[_ok(content=""), _ok("补上的回答")])
    assistant, sleeps = _assistant(monkeypatch, completions)
    result = await assistant.chat_openai_with_metadata("问题", "系统", market="cn")
    assert result["content"] == "补上的回答"
    assert sleeps == [0.5]


@pytest.mark.asyncio
async def test_slow_provider_times_out_and_is_retried(monkeypatch):
    class Slow:
        calls = 0

        async def create(self, **kwargs):
            Slow.calls += 1
            if Slow.calls < 3:
                await asyncio.sleep(5)
            return _ok("第三次及时返回")

    assistant, sleeps = _assistant(monkeypatch, Slow())
    monkeypatch.setattr(settings, "AI_TIMEOUT_SECONDS", 1.0)
    result = await assistant.chat_openai_with_metadata("问题", "系统", market="cn")
    assert result["content"] == "第三次及时返回"
    assert Slow.calls == 3
    assert sleeps == [0.5, 1.0]


@pytest.mark.asyncio
async def test_missing_provider_has_its_own_code(monkeypatch):
    assistant = AIAssistant()
    assistant.cn_client = None
    with pytest.raises(ModelGatewayError) as caught:
        await assistant.chat_openai_with_metadata("问题", "系统", market="cn")
    assert caught.value.code == PROVIDER_NOT_CONFIGURED
    assert "not configured" in str(caught.value)


@pytest.mark.asyncio
async def test_openrouter_metadata_records_the_real_upstream_and_model(monkeypatch):
    completions = FlakyCompletions(script=[_ok(model="deepseek/deepseek-v3.2", provider="DeepInfra")])
    assistant, _ = _assistant(monkeypatch, completions, market="global")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "test-key")
    result = await assistant.chat_openai_with_metadata("question", "system", market="global")
    meta = result["metadata"]
    assert meta["gateway"] == "openrouter"
    assert meta["provider"] == "DeepInfra"
    assert meta["model"] == "deepseek/deepseek-v3.2"
    assert meta["requested_model"] == settings.OPENROUTER_MODEL_QUALITY


@pytest.mark.asyncio
async def test_openrouter_without_upstream_field_does_not_guess(monkeypatch):
    completions = FlakyCompletions(script=[_ok(model="qwen/qwen3-30b-a3b-instruct-2507")])
    assistant, _ = _assistant(monkeypatch, completions, market="global")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "test-key")
    meta = (await assistant.chat_openai_with_metadata("question", "system", market="global"))["metadata"]
    assert meta["gateway"] == "openrouter"
    assert meta["provider"] is None
    assert meta["model"] == "qwen/qwen3-30b-a3b-instruct-2507"


@pytest.mark.asyncio
async def test_direct_provider_metadata_names_that_provider(monkeypatch):
    completions = FlakyCompletions(script=[_ok(model="deepseek-chat")])
    assistant, _ = _assistant(monkeypatch, completions)
    meta = (await assistant.chat_openai_with_metadata("问题", "系统", market="cn"))["metadata"]
    assert meta["provider"] == "deepseek"
    assert meta["gateway"] is None


@pytest.mark.asyncio
async def test_thirty_percent_injected_failures_stay_under_two_percent_for_users(monkeypatch):
    """验收：上游注入 30% 失败（超时/断连/5xx），2000 次用户请求的失败率要低于 2%。"""
    completions = FlakyCompletions(failure_rate=0.30, seed=20261204)
    assistant, _ = _assistant(monkeypatch, completions)
    failures = 0
    total = 2000
    for index in range(total):
        try:
            await assistant.chat_openai_with_metadata(f"问题{index}", "系统", market="cn")
        except ModelGatewayError as error:
            assert error.code == MODEL_UNAVAILABLE
            failures += 1
    upstream_failure_rate = 1 - (total - failures) / completions.calls  # 每次成功调用对应一个成功请求
    user_failure_rate = failures / total
    print(f"30% 注入: 上游调用 {completions.calls} 次, 上游失败率 {upstream_failure_rate:.4f}, "
          f"用户失败 {failures}/{total} = {user_failure_rate:.4f}")
    assert upstream_failure_rate > 0.25
    assert user_failure_rate < 0.02


@pytest.mark.asyncio
async def test_stream_retries_before_first_token_and_reports_code_after(monkeypatch):
    async def chunks(*pieces):
        for piece in pieces:
            yield SimpleNamespace(choices=[SimpleNamespace(finish_reason=None, delta=SimpleNamespace(content=piece))])

    class Streams:
        calls = 0

        async def create(self, **kwargs):
            Streams.calls += 1
            if Streams.calls == 1:
                raise APIConnectionError(request=_REQ)
            return chunks("答", "案")

    assistant, sleeps = _assistant(monkeypatch, Streams())
    output = [part async for part in assistant.stream_openai("问题", "系统", market="cn")]
    assert output == ["答", "案"]
    assert Streams.calls == 2
    assert sleeps == [0.5]


@pytest.mark.asyncio
async def test_empty_stream_is_an_error_not_a_silent_success(monkeypatch):
    async def nothing():
        if False:
            yield None

    class Empty:
        async def create(self, **kwargs):
            return nothing()

    assistant, _ = _assistant(monkeypatch, Empty())
    with pytest.raises(ModelGatewayError) as caught:
        [part async for part in assistant.stream_openai("问题", "系统", market="cn")]
    assert caught.value.code == MODEL_UNAVAILABLE


# ---- 接口层：失败回 503 + 错误码，成功才扣额度 --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_chat_json_failure_is_503_with_code_and_does_not_consume_quota(client, auth_headers, monkeypatch):
    from app.api.v1 import ai_assistant as api

    completions = FlakyCompletions(failure_rate=1.0)
    monkeypatch.setattr(settings, "AI_RETRY_BACKOFF_SECONDS", 0.0)
    monkeypatch.setattr(api.ai_assistant, "cn_client", SimpleNamespace(chat=SimpleNamespace(completions=completions)))
    monkeypatch.setattr(api.ai_assistant, "cn_provider", "deepseek")
    monkeypatch.setattr(api.ai_assistant, "cn_model", "deepseek-chat")
    consumed = []

    async def count_consume(user, db):
        consumed.append(user.id)

    monkeypatch.setattr(api, "consume_ai_quota", count_consume)
    response = await client.post("/api/v1/ai/chat-json", json={"message": "请解释光伏容量因子"}, headers=auth_headers)
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["error"] == MODEL_UNAVAILABLE
    assert detail["message"] == "AI 服务暂时不可用，请稍后重试"
    assert completions.calls == 1 + model_max_retries()
    assert consumed == []


@pytest.mark.asyncio
async def test_chat_json_success_after_retries_consumes_quota_once(client, auth_headers, monkeypatch):
    from app.api.v1 import ai_assistant as api

    completions = FlakyCompletions(script=[_server_error(), _server_error(), _ok("容量因子需结合项目所在地计算。")])
    monkeypatch.setattr(settings, "AI_RETRY_BACKOFF_SECONDS", 0.0)
    monkeypatch.setattr(api.ai_assistant, "cn_client", SimpleNamespace(chat=SimpleNamespace(completions=completions)))
    monkeypatch.setattr(api.ai_assistant, "cn_provider", "deepseek")
    monkeypatch.setattr(api.ai_assistant, "cn_model", "deepseek-chat")
    consumed = []

    async def count_consume(user, db):
        consumed.append(user.id)

    monkeypatch.setattr(api, "consume_ai_quota", count_consume)
    response = await client.post("/api/v1/ai/chat-json", json={"message": "请解释光伏容量因子"}, headers=auth_headers)
    assert response.status_code == 200, response.text
    assert response.json()["ai_metadata"]["attempts"] == 3
    assert response.json()["ai_metadata"]["provider"] == "deepseek"
    assert len(consumed) == 1


@pytest.mark.asyncio
async def test_streaming_chat_failure_is_503_not_an_empty_200(client, auth_headers, monkeypatch):
    from app.api.v1 import ai_assistant as api

    completions = FlakyCompletions(failure_rate=1.0)
    monkeypatch.setattr(settings, "AI_RETRY_BACKOFF_SECONDS", 0.0)
    monkeypatch.setattr(api.ai_assistant, "cn_client", SimpleNamespace(chat=SimpleNamespace(completions=completions)))
    monkeypatch.setattr(api.ai_assistant, "cn_provider", "deepseek")
    monkeypatch.setattr(api.ai_assistant, "cn_model", "deepseek-chat")
    consumed = []

    async def count_consume(user, db):
        consumed.append(user.id)

    monkeypatch.setattr(api, "consume_ai_quota", count_consume)
    response = await client.post("/api/v1/ai/chat", params={"message": "请解释光伏容量因子"}, headers=auth_headers)
    assert response.status_code == 503
    assert response.json()["detail"]["error"] == MODEL_UNAVAILABLE
    assert consumed == []
