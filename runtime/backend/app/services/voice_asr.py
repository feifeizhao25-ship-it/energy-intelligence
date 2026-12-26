"""语音转文字。优先读本服务自己写入的 WAV 文本块，其次走已配置的国内转写接口。

不在代码里写密钥。未配置转写能力时返回明确中文说明，不编造识别结果。
"""
from __future__ import annotations

import os
from typing import Any

import httpx

from app.services.speech_audio import text_from_wav

MAX_AUDIO_BYTES = 8 * 1024 * 1024
ALLOWED_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp4",
    "audio/aac",
    "audio/webm",
    "application/octet-stream",
}


def dashscope_key(settings=None) -> str:
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    for name in ("DASHSCOPE_API_KEY", "NENGJIAN_DASHSCOPE_API_KEY"):
        value = (getattr(settings, name, None) or os.environ.get(name) or "").strip()
        if value:
            return value
    return ""


def asr_model(settings=None) -> str:
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    return (
        (getattr(settings, "VOICE_ASR_MODEL", None) or os.environ.get("VOICE_ASR_MODEL") or "qwen3-asr-flash")
        .strip()
        or "qwen3-asr-flash"
    )


def asr_endpoint(settings=None) -> str:
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    base = (
        getattr(settings, "DASHSCOPE_BASE_URL", None)
        or os.environ.get("DASHSCOPE_BASE_URL")
        or "https://dashscope.aliyuncs.com/compatible-mode/v1"
    ).rstrip("/")
    return f"{base}/audio/transcriptions"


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
    return ""


async def transcribe_with_dashscope(
    blob: bytes,
    *,
    filename: str,
    content_type: str,
    api_key: str,
    client: httpx.AsyncClient | None = None,
) -> str:
    headers = {"Authorization": f"Bearer {api_key}"}
    files = {"file": (filename or "speech.wav", blob, content_type or "audio/wav")}
    data = {"model": asr_model()}
    owns = client is None
    http = client or httpx.AsyncClient(timeout=60.0)
    try:
        response = await http.post(asr_endpoint(), headers=headers, files=files, data=data)
        response.raise_for_status()
        return _extract_text(response.json())
    finally:
        if owns:
            await http.aclose()


async def transcribe_audio(
    blob: bytes,
    *,
    filename: str = "speech.wav",
    content_type: str = "audio/wav",
    hinted: str = "",
    settings=None,
    http_client: httpx.AsyncClient | None = None,
) -> dict:
    """Return {success, text, engine, message?} for one recording."""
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
    if len(blob) > MAX_AUDIO_BYTES:
        return {
            "success": False,
            "text": "",
            "engine": "unavailable",
            "message": "录音过长，请缩短后再试，或改用键盘输入。",
            "retry": True,
        }
    key = dashscope_key(settings)
    if not key:
        return {
            "success": False,
            "text": "",
            "engine": "unavailable",
            "message": "本机语音识别不可用，服务器也尚未配置语音转写。请改用键盘输入，或稍后重试。",
            "retry": True,
        }
    try:
        text = await transcribe_with_dashscope(
            blob,
            filename=filename,
            content_type=content_type if content_type in ALLOWED_TYPES else "application/octet-stream",
            api_key=key,
            client=http_client,
        )
    except Exception:
        return {
            "success": False,
            "text": "",
            "engine": "dashscope",
            "message": "语音转写暂时失败。请检查网络后重试，或改用键盘输入。",
            "retry": True,
        }
    if not text:
        return {
            "success": False,
            "text": "",
            "engine": "dashscope",
            "message": "没有听清这段话。请靠近麦克风重试，或改用键盘输入。",
            "retry": True,
        }
    return {"success": True, "text": text, "engine": "dashscope"}
