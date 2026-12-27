"""语音转文字。优先读本服务自己写入的 WAV 文本块，其次走已配置的国内转写接口。

国内版默认：配置了 MiniMax 密钥时优先 MiniMax asr-1.0；失败后再降级智谱 GLM、
通义 DashScope，以及 VOICE_ASR_ENDPOINT 指定的兼容国内端点。
不在代码里写密钥。未配置转写能力时返回明确中文说明，不编造识别结果。
"""
from __future__ import annotations

import os
from typing import Any

import httpx

from app.services.speech_audio import text_from_wav
from app.services.voice_guard import MAX_AUDIO_BYTES, audio_limit_error, is_silent_wav

ALLOWED_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp4",
    "audio/aac",
    "audio/webm",
    "audio/m4a",
    "audio/x-m4a",
    "application/octet-stream",
}

GLM_DEFAULT_ENDPOINT = "https://open.bigmodel.cn/api/paas/v4/audio/transcriptions"
GLM_DEFAULT_MODEL = "glm-asr-2512"
MINIMAX_DEFAULT_BASE = "https://api.minimaxi.com"
MINIMAX_DEFAULT_ASR_PATH = "/v1/speech_to_text"
MINIMAX_DEFAULT_MODEL = "asr-1.0"


def _setting(settings, name: str, env_name: str | None = None) -> str:
    env_name = env_name or name
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    return (getattr(settings, name, None) or os.environ.get(env_name) or "").strip()


def dashscope_key(settings=None) -> str:
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    for name in ("DASHSCOPE_API_KEY", "NENGJIAN_DASHSCOPE_API_KEY"):
        value = (getattr(settings, name, None) or os.environ.get(name) or "").strip()
        if value:
            return value
    return ""


def glm_key(settings=None) -> str:
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    for name in ("GLM_API_KEY", "NENGJIAN_GLM_API_KEY"):
        value = (getattr(settings, name, None) or os.environ.get(name) or "").strip()
        if value:
            return value
    return ""


def minimax_key(settings=None) -> str:
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    for name in ("MINIMAX_CN_API_KEY", "NENGJIAN_MINIMAX_CN_API_KEY", "MINIMAX_API_KEY"):
        value = (getattr(settings, name, None) or os.environ.get(name) or "").strip()
        if value:
            return value
    return ""


def asr_model(settings=None) -> str:
    return _setting(settings, "VOICE_ASR_MODEL") or "qwen3-asr-flash"


def glm_asr_model(settings=None) -> str:
    return _setting(settings, "VOICE_ASR_GLM_MODEL") or GLM_DEFAULT_MODEL


def minimax_asr_model(settings=None) -> str:
    return _setting(settings, "MINIMAX_CN_ASR_MODEL") or MINIMAX_DEFAULT_MODEL


def asr_endpoint(settings=None) -> str:
    custom = _setting(settings, "VOICE_ASR_ENDPOINT")
    if custom:
        return custom.rstrip("/")
    base = (
        _setting(settings, "DASHSCOPE_BASE_URL")
        or "https://dashscope.aliyuncs.com/compatible-mode/v1"
    ).rstrip("/")
    return f"{base}/audio/transcriptions"


def glm_asr_endpoint(settings=None) -> str:
    custom = _setting(settings, "VOICE_ASR_ENDPOINT")
    if custom:
        return custom.rstrip("/")
    base = (_setting(settings, "GLM_BASE_URL") or "https://open.bigmodel.cn/api/paas/v4/").rstrip("/")
    if base.endswith("/audio/transcriptions"):
        return base
    return f"{base}/audio/transcriptions"


def minimax_asr_endpoint(settings=None) -> str:
    custom = _setting(settings, "MINIMAX_CN_ASR_URL")
    default = f"{MINIMAX_DEFAULT_BASE}{MINIMAX_DEFAULT_ASR_PATH}"
    if custom and custom.rstrip("/") != default:
        return custom.rstrip("/")
    base = (_setting(settings, "MINIMAX_CN_BASE_URL") or MINIMAX_DEFAULT_BASE).rstrip("/")
    if base.endswith("/speech_to_text"):
        return base
    if base.endswith("/v1"):
        return f"{base}/speech_to_text"
    return f"{base}{MINIMAX_DEFAULT_ASR_PATH}"


def asr_provider(settings=None) -> str:
    forced = (_setting(settings, "VOICE_ASR_PROVIDER") or "auto").lower()
    if forced in {"minimax", "glm", "dashscope", "custom"}:
        return forced
    if minimax_key(settings):
        return "minimax"
    if glm_key(settings):
        return "glm"
    if dashscope_key(settings):
        return "dashscope"
    if _setting(settings, "VOICE_ASR_ENDPOINT") and (
        _setting(settings, "VOICE_ASR_API_KEY") or glm_key(settings) or dashscope_key(settings) or minimax_key(settings)
    ):
        return "custom"
    return ""


def asr_fallback_chain(settings=None) -> list[str]:
    """自动模式下的尝试顺序。强制指定某一家时只走那一家。"""
    forced = (_setting(settings, "VOICE_ASR_PROVIDER") or "auto").lower()
    if forced in {"minimax", "glm", "dashscope", "custom"}:
        return [forced]
    chain: list[str] = []
    if minimax_key(settings):
        chain.append("minimax")
    if glm_key(settings):
        chain.append("glm")
    if dashscope_key(settings):
        chain.append("dashscope")
    if _setting(settings, "VOICE_ASR_ENDPOINT") and (
        _setting(settings, "VOICE_ASR_API_KEY") or glm_key(settings) or dashscope_key(settings)
    ):
        if "custom" not in chain:
            chain.append("custom")
    return chain


def _extract_text(payload: Any) -> str:
    if isinstance(payload, str):
        return payload.strip()
    if not isinstance(payload, dict):
        return ""
    for key in ("text", "transcript", "result"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            nested = _extract_text(value)
            if nested:
                return nested
    output = payload.get("output")
    if output is not None:
        return _extract_text(output)
    data = payload.get("data")
    if data is not None and data is not payload:
        return _extract_text(data)
    return ""


def _extract_duration(payload: Any) -> float | None:
    if not isinstance(payload, dict):
        return None
    value = payload.get("duration")
    if isinstance(value, (int, float)):
        return float(value)
    for nested_key in ("data", "output", "result"):
        nested = payload.get(nested_key)
        found = _extract_duration(nested)
        if found is not None:
            return found
    return None


async def _post_transcription(
    blob: bytes,
    *,
    filename: str,
    content_type: str,
    api_key: str,
    endpoint: str,
    model: str,
    extra: dict | None = None,
    extra_headers: dict | None = None,
    client: httpx.AsyncClient | None = None,
) -> tuple[str, float | None]:
    headers = {"Authorization": f"Bearer {api_key}", **(extra_headers or {})}
    files = {"file": (filename or "speech.wav", blob, content_type or "audio/wav")}
    data = {"model": model, **(extra or {})}
    owns = client is None
    http = client or httpx.AsyncClient(timeout=60.0)
    try:
        response = await http.post(endpoint, headers=headers, files=files, data=data)
        response.raise_for_status()
        payload = response.json()
        return _extract_text(payload), _extract_duration(payload)
    finally:
        if owns:
            await http.aclose()


async def transcribe_with_dashscope(
    blob: bytes,
    *,
    filename: str,
    content_type: str,
    api_key: str,
    client: httpx.AsyncClient | None = None,
) -> str:
    text, _duration = await _post_transcription(
        blob,
        filename=filename,
        content_type=content_type,
        api_key=api_key,
        endpoint=asr_endpoint(),
        model=asr_model(),
        client=client,
    )
    return text


async def transcribe_with_glm(
    blob: bytes,
    *,
    filename: str,
    content_type: str,
    api_key: str,
    client: httpx.AsyncClient | None = None,
) -> str:
    text, _duration = await _post_transcription(
        blob,
        filename=filename,
        content_type=content_type,
        api_key=api_key,
        endpoint=glm_asr_endpoint(),
        model=glm_asr_model(),
        extra={"stream": "false"},
        client=client,
    )
    return text


async def transcribe_with_minimax(
    blob: bytes,
    *,
    filename: str,
    content_type: str,
    api_key: str,
    settings=None,
    client: httpx.AsyncClient | None = None,
) -> tuple[str, float | None]:
    return await _post_transcription(
        blob,
        filename=filename,
        content_type=content_type,
        api_key=api_key,
        endpoint=minimax_asr_endpoint(settings),
        model=minimax_asr_model(settings),
        extra={"response_format": "json"},
        extra_headers={"language": "zh"},
        client=client,
    )


def _provider_key(provider: str, settings=None) -> str:
    if provider == "minimax":
        return minimax_key(settings)
    if provider == "glm":
        return glm_key(settings)
    if provider == "dashscope":
        return dashscope_key(settings)
    if provider == "custom":
        return _setting(settings, "VOICE_ASR_API_KEY") or glm_key(settings) or dashscope_key(settings) or minimax_key(settings)
    return ""


async def _run_provider(
    provider: str,
    blob: bytes,
    *,
    filename: str,
    content_type: str,
    api_key: str,
    settings=None,
    http_client: httpx.AsyncClient | None = None,
) -> tuple[str, float | None, str]:
    safe_type = content_type if content_type in ALLOWED_TYPES else "application/octet-stream"
    if provider == "minimax":
        text, duration = await transcribe_with_minimax(
            blob,
            filename=filename,
            content_type=safe_type,
            api_key=api_key,
            settings=settings,
            client=http_client,
        )
        return text, duration, "minimax"
    if provider == "glm":
        text = await transcribe_with_glm(
            blob,
            filename=filename,
            content_type=safe_type,
            api_key=api_key,
            client=http_client,
        )
        return text, None, "glm"
    text = await transcribe_with_dashscope(
        blob,
        filename=filename,
        content_type=safe_type,
        api_key=api_key,
        client=http_client,
    )
    engine = "dashscope" if provider == "dashscope" else "custom"
    return text, None, engine


async def transcribe_audio(
    blob: bytes,
    *,
    filename: str = "speech.wav",
    content_type: str = "audio/wav",
    hinted: str = "",
    settings=None,
    http_client: httpx.AsyncClient | None = None,
) -> dict:
    """Return {success, text, engine, duration?, message?} for one recording."""
    hinted = (hinted or "").strip()
    recovered = text_from_wav(blob) if blob else ""
    if hinted or recovered:
        return {
            "success": True,
            "text": hinted or recovered,
            "engine": "embedded-text" if recovered and not hinted else "client-transcript",
        }
    if not blob:
        return {
            "success": False,
            "text": "",
            "engine": "unavailable",
            "message": "没有收到录音。请重新按住说话，或改用键盘输入。",
            "retry": True,
        }
    limit_message = audio_limit_error(blob)
    if limit_message:
        return {
            "success": False,
            "text": "",
            "engine": "unavailable",
            "message": limit_message,
            "retry": True,
        }
    if len(blob) > MAX_AUDIO_BYTES:
        return {
            "success": False,
            "text": "",
            "engine": "unavailable",
            "message": "录音过长，请缩短后再试，或改用键盘输入。",
            "retry": True,
        }
    if is_silent_wav(blob):
        return {
            "success": False,
            "text": "",
            "engine": "unavailable",
            "message": "未检测到有效语音，请重试",
            "retry": True,
        }
    chain = asr_fallback_chain(settings)
    if not chain:
        return {
            "success": False,
            "text": "",
            "engine": "unavailable",
            "message": "本机语音识别不可用，服务器也尚未配置语音转写。请在服务器设置 MINIMAX_CN_API_KEY、GLM_API_KEY 或 DASHSCOPE_API_KEY 后重试，或改用键盘输入。",
            "retry": True,
        }
    last_engine = chain[0]
    saw_key = False
    heard_empty = False
    for provider in chain:
        key = _provider_key(provider, settings)
        if not key:
            continue
        saw_key = True
        last_engine = provider if provider != "custom" else "custom"
        try:
            text, duration, engine = await _run_provider(
                provider,
                blob,
                filename=filename,
                content_type=content_type,
                api_key=key,
                settings=settings,
                http_client=http_client,
            )
        except Exception:
            continue
        if not text:
            last_engine = engine
            # MiniMax 已正常返回但没有识别出文字，按静音/无效语音处理，不再降级 GLM。
            if provider == "minimax":
                return {
                    "success": False,
                    "text": "",
                    "engine": engine,
                    "message": "未检测到有效语音，请重试",
                    "retry": True,
                }
            heard_empty = True
            continue
        result = {"success": True, "text": text, "engine": engine}
        if duration is not None:
            result["duration"] = duration
        return result
    if not saw_key:
        return {
            "success": False,
            "text": "",
            "engine": "unavailable",
            "message": "本机语音识别不可用，服务器也尚未配置语音转写。请改用键盘输入，或稍后重试。",
            "retry": True,
        }
    if heard_empty:
        return {
            "success": False,
            "text": "",
            "engine": last_engine,
            "message": "未检测到有效语音，请重试",
            "retry": True,
        }
    return {
        "success": False,
        "text": "",
        "engine": last_engine,
        "message": "语音转写暂时失败。请检查网络后重试，或改用键盘输入。",
        "retry": True,
    }
