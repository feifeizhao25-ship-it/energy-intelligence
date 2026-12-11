"""Market-isolated AI provider routing for Energy Intelligence."""

import asyncio
from time import monotonic
from anthropic import Anthropic
from fastapi import HTTPException
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
)
from app.config import settings

# DeepSeek 思考模式和正文共用同一份 max_tokens。预算耗尽时 finish_reason=length，
# 正文可能在句中截断，也可能被思考过程挤成空字符串。
INCOMPLETE_NOTICE = {
    "cn": "回答未完成：已达到生成长度上限，内容可能在句中截断。请缩短问题或分步提问。",
    "global": "Answer incomplete: the reply hit the length limit and may stop mid-sentence. Please shorten the question or ask in steps.",
}


# 统一错误码（接口层按码给出 HTTP 状态和用户文案）：
#   PROVIDER_NOT_CONFIGURED 没配模型；MODEL_UNAVAILABLE 超时/断连/限流/5xx/空正文，重试后仍失败；
#   PROVIDER_REJECTED 上游拒绝（鉴权、权限、参数），不重试；CIRCUIT_OPEN 熔断冷却中。
PROVIDER_NOT_CONFIGURED = "PROVIDER_NOT_CONFIGURED"
MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"
PROVIDER_REJECTED = "PROVIDER_REJECTED"
CIRCUIT_OPEN = "CIRCUIT_OPEN"


class ModelGatewayError(RuntimeError):
    """模型调用失败。继承 RuntimeError，原有 ``except RuntimeError`` 仍能接住。"""

    def __init__(self, code: str, message: str, *, retryable: bool = False, attempts: int = 0,
                 provider: str | None = None, model: str | None = None):
        super().__init__(message)
        self.code = code
        self.retryable = retryable
        self.attempts = attempts
        self.provider = provider
        self.model = model


class EmptyModelContent(RuntimeError):
    """上游返回 200 但正文为空：按可重试处理，最终失败时不扣额度。"""


_NON_RETRYABLE = (AuthenticationError, PermissionDeniedError, BadRequestError, NotFoundError, UnprocessableEntityError)
_RETRYABLE = (APITimeoutError, APIConnectionError, RateLimitError, asyncio.TimeoutError, TimeoutError, ConnectionError,
              EmptyModelContent)


def is_retryable(error: BaseException) -> bool:
    """只重试超时、断连、限流、5xx、空正文；鉴权/参数错误重试也不会成功，还可能重复计费。"""
    if isinstance(error, ModelGatewayError):
        return error.retryable
    if isinstance(error, _NON_RETRYABLE):
        return False
    if isinstance(error, _RETRYABLE):
        return True
    if isinstance(error, APIStatusError):
        return error.status_code in (408, 409, 429) or error.status_code >= 500
    # 其他未分类异常（SDK 内部错误、网络库异常）按临时故障处理
    return True


def _setting_float(name: str, default: float, minimum: float) -> float:
    try:
        value = float(getattr(settings, name, default))
    except (TypeError, ValueError):
        return default
    return value if value >= minimum else default


def model_timeout_seconds() -> float:
    return _setting_float("AI_TIMEOUT_SECONDS", 30.0, 1.0)


def model_max_retries() -> int:
    """重试次数（不含首次）。默认 3，最少 2：单家 30% 失败率下用户失败率约 0.3^4≈0.8%。"""
    try:
        value = int(getattr(settings, "AI_MAX_RETRIES", 3))
    except (TypeError, ValueError):
        value = 3
    return max(2, value)


def backoff_seconds(retry_index: int) -> float:
    """指数退避：base × 2^n（n 从 0 起），上限 AI_RETRY_BACKOFF_MAX_SECONDS。"""
    base = _setting_float("AI_RETRY_BACKOFF_SECONDS", 0.5, 0.0)
    cap = _setting_float("AI_RETRY_BACKOFF_MAX_SECONDS", 8.0, 0.0)
    return min(cap, base * (2 ** retry_index))


def upstream_provider(response) -> str | None:
    """OpenRouter 在响应体里返回实际承接请求的上游（如 DeepInfra）。没有就返回 None，不猜。"""
    value = getattr(response, "provider", None)
    if value is None:
        extra = getattr(response, "model_extra", None) or {}
        value = extra.get("provider") if isinstance(extra, dict) else None
    return value if isinstance(value, str) and value.strip() else None


class AIAssistant:
    """Route CN data only to direct domestic providers and GL data globally."""

    def __init__(self):
        self.cn_client = None
        self.cn_provider = None
        self.cn_model = None
        # 批量文本优先 DeepSeek；百炼 qwen3.5-plus 留给高风险复核；智谱作兜底。
        if settings.DEEPSEEK_API_KEY:
            self.cn_provider, self.cn_model = "deepseek", settings.DEEPSEEK_MODEL
            self.cn_client = AsyncOpenAI(api_key=settings.DEEPSEEK_API_KEY, base_url=settings.DEEPSEEK_BASE_URL,
                                         timeout=model_timeout_seconds(), max_retries=0)
        elif settings.DASHSCOPE_API_KEY:
            self.cn_provider, self.cn_model = "dashscope", settings.DASHSCOPE_MODEL
            self.cn_client = AsyncOpenAI(api_key=settings.DASHSCOPE_API_KEY, base_url=settings.DASHSCOPE_BASE_URL,
                                         timeout=model_timeout_seconds(), max_retries=0)
        elif settings.GLM_API_KEY:
            self.cn_provider, self.cn_model = "glm", settings.GLM_MODEL
            self.cn_client = AsyncOpenAI(api_key=settings.GLM_API_KEY, base_url=settings.GLM_BASE_URL,
                                         timeout=model_timeout_seconds(), max_retries=0)

        cn_edition = (settings.APP_EDITION or "").lower() == "cn"
        if cn_edition:
            self.openai_client = None
            self.anthropic_client = None
        else:
            self.openai_client = (
                AsyncOpenAI(
                    api_key=settings.OPENROUTER_API_KEY or settings.OPENAI_API_KEY,
                    base_url=settings.OPENROUTER_BASE_URL if settings.OPENROUTER_API_KEY else None,
                    default_headers={"HTTP-Referer": "https://energyiq.tianji-astrology.com", "X-Title": "Energy Intelligence"}
                    if settings.OPENROUTER_API_KEY else None,
                    # 重试由本类统一做（见 _call_with_retries），SDK 自带重试关掉，避免叠加
                    timeout=model_timeout_seconds(), max_retries=0,
                ) if (settings.OPENROUTER_API_KEY or settings.OPENAI_API_KEY) else None
            )
            self.anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY) if settings.ANTHROPIC_API_KEY else None
        self.openrouter_failures = 0
        self.openrouter_open_until = 0.0
        self._sleep = asyncio.sleep  # 测试里替换，验证退避间隔

    @staticmethod
    def _normalize_market(market: str) -> str:
        return "global" if market == "global" else "cn"

    def _provider(self, market: str):
        market = self._normalize_market(market)
        if market == "cn":
            if self.cn_client is None:
                raise ModelGatewayError(PROVIDER_NOT_CONFIGURED, "CN AI provider is not configured")
            return self.cn_client, self.cn_provider, self.cn_model, None
        if self.openai_client is None:
            raise ModelGatewayError(PROVIDER_NOT_CONFIGURED, "Global AI provider is not configured")
        if settings.OPENROUTER_API_KEY:
            return self.openai_client, "openrouter", settings.OPENROUTER_MODEL_QUALITY, {
                "models": [settings.OPENROUTER_MODEL_QUALITY, settings.OPENROUTER_MODEL_FAST, "google/gemini-2.5-flash"],
                "provider": {"data_collection": "deny", "zdr": True, "require_parameters": True},
            }
        return self.openai_client, "openai", "gpt-4o", None

    def _assert_openrouter_available(self, market: str) -> None:
        if market == "global" and settings.OPENROUTER_API_KEY and monotonic() < self.openrouter_open_until:
            raise ModelGatewayError(CIRCUIT_OPEN, "OpenRouter circuit is open; retry after cooldown")

    def _record_openrouter_failure(self, market: str) -> None:
        if market != "global" or not settings.OPENROUTER_API_KEY:
            return
        self.openrouter_failures += 1
        if self.openrouter_failures >= max(1, settings.OPENROUTER_CIRCUIT_FAILURES):
            self.openrouter_open_until = monotonic() + max(1, settings.OPENROUTER_CIRCUIT_COOLDOWN_SECONDS)

    def _reset_openrouter_circuit(self, market: str) -> None:
        if market == "global" and settings.OPENROUTER_API_KEY:
            self.openrouter_failures = 0
            self.openrouter_open_until = 0.0

    @staticmethod
    def _max_tokens() -> int:
        try:
            value = int(settings.AI_MAX_TOKENS)
        except (TypeError, ValueError):
            return 4000
        return value if value >= 1 else 4000

    @staticmethod
    def _extra_body(provider: str, extra_body):
        """DeepSeek 默认会思考，思考文本和回答共用长度预算。事实回答关掉思考。"""
        if provider != "deepseek":
            return extra_body
        merged = dict(extra_body or {})
        thinking = dict(merged.get("thinking") or {})
        thinking["type"] = "disabled"
        merged["thinking"] = thinking
        return merged

    @staticmethod
    def incomplete_notice(market: str) -> str:
        return INCOMPLETE_NOTICE["global" if market == "global" else "cn"]

    def _with_incomplete_notice(self, content: str, market: str) -> str:
        notice = self.incomplete_notice(market)
        text = (content or "").strip()
        if not text:
            return notice
        if notice in text:
            return text
        return f"{text}\n\n{notice}"

    async def chat_openai(self, message: str, system_prompt: str, *, market: str = "cn") -> str:
        result = await self.chat_openai_with_metadata(message, system_prompt, market=market)
        return result["content"]

    async def _call_with_retries(self, make_call, *, provider: str, model: str):
        """超时 + 指数退避重试。只重试临时故障；返回 (结果, 尝试次数)。"""
        retries = model_max_retries()
        timeout = model_timeout_seconds()
        attempt = 0
        while True:
            attempt += 1
            try:
                return await asyncio.wait_for(make_call(), timeout=timeout), attempt
            except HTTPException:
                raise
            except Exception as error:  # noqa: BLE001 - 统一归类为网关错误码
                retryable = is_retryable(error)
                if not retryable or attempt > retries:
                    code = MODEL_UNAVAILABLE if retryable else PROVIDER_REJECTED
                    raise ModelGatewayError(
                        code, f"{code}: {type(error).__name__}: {error}", retryable=False,
                        attempts=attempt, provider=provider, model=model,
                    ) from error
                await self._sleep(backoff_seconds(attempt - 1))

    async def chat_openai_with_metadata(
        self, message: str, system_prompt: str, *, market: str = "cn", user_id: str | None = None,
    ) -> dict:
        market = self._normalize_market(market)
        from app.services.model_cost_cap import release_model_call, reserve_model_call

        client, provider, model, extra_body = self._provider(market)
        self._assert_openrouter_available(market)
        started_at = monotonic()
        reserved = None
        request = dict(
            model=model,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": message}],
            max_tokens=self._max_tokens(),
            temperature=0.4,
            extra_body=self._extra_body(provider, extra_body),
        )

        async def one_call():
            response = await client.chat.completions.create(**request)
            choice = response.choices[0]
            finish = getattr(choice, "finish_reason", None) or ""
            text = (getattr(choice.message, "content", None) or "").strip()
            if finish != "length" and not text:
                raise EmptyModelContent("AI provider returned empty content")
            return response, choice, finish, text

        try:
            # 费用上限按一次用户请求预占；最终失败时退回
            reserved = reserve_model_call(market, user_id)
            (response, choice, finish_reason, content), attempts = await self._call_with_retries(
                one_call, provider=provider, model=model,
            )
        except HTTPException:
            raise
        except Exception:
            release_model_call(market, user_id, reserved)
            self._record_openrouter_failure(market)
            raise
        incomplete = finish_reason == "length"
        if incomplete:
            content = self._with_incomplete_notice(content, market)
        self._reset_openrouter_circuit(market)
        usage = response.usage
        gateway = "openrouter" if provider == "openrouter" else None
        return {"content": content, "metadata": {
            # 如实记录：经 OpenRouter 时 provider 是它返回的实际上游（未返回则为 None），gateway 记 openrouter；
            # model 取响应里实际出答的模型，requested_model 是请求时的首选模型。
            "provider": upstream_provider(response) if gateway else provider,
            "gateway": gateway,
            "market": market, "model": getattr(response, "model", None) or model,
            "requested_model": model,
            "attempts": attempts,
            "tokens_input": usage.prompt_tokens if usage else 0,
            "tokens_output": usage.completion_tokens if usage else 0,
            "tokens_total": usage.total_tokens if usage else 0,
            "latency_ms": int((monotonic() - started_at) * 1000),
            "finish_reason": finish_reason or None,
            "incomplete": incomplete,
        }}

    async def stream_openai(self, message: str, system_prompt: str, *, market: str = "cn", user_id: str | None = None):
        """流式回答。在第一段正文出来之前失败可以重试；出了正文之后失败，抛 MODEL_UNAVAILABLE，不重试（避免重复内容）。"""
        market = self._normalize_market(market)
        from app.services.model_cost_cap import release_model_call, reserve_model_call

        client, provider, model, extra_body = self._provider(market)
        if extra_body is not None:
            extra_body = dict(extra_body)
            extra_body["models"] = [settings.OPENROUTER_MODEL_FAST, settings.OPENROUTER_MODEL_QUALITY, "google/gemini-2.5-flash-lite"]
            model = settings.OPENROUTER_MODEL_FAST
        self._assert_openrouter_available(market)
        timeout = model_timeout_seconds()
        request = dict(
            model=model,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": message}],
            stream=True, max_tokens=self._max_tokens(), temperature=0.7,
            extra_body=self._extra_body(provider, extra_body),
        )

        async def open_stream():
            """打开流并读到第一段正文（或截断标记）为止。"""
            stream = await client.chat.completions.create(**request)
            iterator = stream.__aiter__()
            truncated_early = False
            while True:
                try:
                    chunk = await asyncio.wait_for(iterator.__anext__(), timeout=timeout)
                except StopAsyncIteration:
                    if truncated_early:
                        return iterator, None, True, True
                    raise EmptyModelContent("AI provider returned empty content")
                choices = getattr(chunk, "choices", None) or []
                if not choices:
                    continue
                choice = choices[0]
                if getattr(choice, "finish_reason", None) == "length":
                    truncated_early = True
                delta = getattr(choice, "delta", None)
                piece = getattr(delta, "content", None) if delta is not None else None
                if piece:
                    return iterator, piece, truncated_early, False

        reserved = None
        produced = False
        try:
            reserved = reserve_model_call(market, user_id)
            (iterator, first, truncated, finished), _attempts = await self._call_with_retries(
                open_stream, provider=provider, model=model,
            )
            if first:
                produced = True
                yield first
            while not finished:
                try:
                    chunk = await asyncio.wait_for(iterator.__anext__(), timeout=timeout)
                except StopAsyncIteration:
                    break
                except Exception as error:  # noqa: BLE001
                    raise ModelGatewayError(
                        MODEL_UNAVAILABLE, f"{MODEL_UNAVAILABLE}: stream interrupted: {type(error).__name__}: {error}",
                        provider=provider, model=model,
                    ) from error
                choices = getattr(chunk, "choices", None) or []
                if not choices:
                    continue
                choice = choices[0]
                if getattr(choice, "finish_reason", None) == "length":
                    truncated = True
                delta = getattr(choice, "delta", None)
                piece = getattr(delta, "content", None) if delta is not None else None
                if piece:
                    produced = True
                    yield piece
            if truncated:
                notice = self.incomplete_notice(market)
                yield f"\n\n{notice}" if produced else notice
        except HTTPException:
            raise
        except Exception:
            release_model_call(market, user_id, reserved)
            self._record_openrouter_failure(market)
            raise
        self._reset_openrouter_circuit(market)

    def chat_anthropic(self, message: str, system_prompt: str) -> str:
        if self.anthropic_client is None:
            raise RuntimeError("Anthropic provider is not configured")
        response = self.anthropic_client.messages.create(
            model="claude-3-5-sonnet-20241022", max_tokens=1500, system=system_prompt,
            messages=[{"role": "user", "content": message}],
        )
        return response.content[0].text


ai_assistant = AIAssistant()
