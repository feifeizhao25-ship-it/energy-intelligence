"""国内云端中文语音合成。优先 MiniMax CN，未配置时返回明确说明，由客户端改用本机朗读。"""
from __future__ import annotations

import os
from typing import Any

import httpx

from app.services.voice_guard import MAX_TTS_CHARS
from app.services.voice_text import speakable_text

DEFAULT_TTS_URL = "https://api.minimaxi.com/v1/t2a_v2"
DEFAULT_TTS_MODEL = "speech-02-hd"
DEFAULT_TTS_VOICE = "female-shaonv"


def _setting(settings, name: str) -> str:
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    return (getattr(settings, name, None) or os.environ.get(name) or "").strip()


def minimax_key(settings=None) -> str:
    if settings is None:
        from app.config import settings as default_settings

        settings = default_settings
    for name in ("MINIMAX_CN_API_KEY", "NENGJIAN_MINIMAX_CN_API_KEY", "MINIMAX_API_KEY"):
        value = (getattr(settings, name, None) or os.environ.get(name) or "").strip()
        if value:
            return value
    return ""


def tts_endpoint(settings=None) -> str:
    return _setting(settings, "MINIMAX_CN_TTS_URL") or DEFAULT_TTS_URL


def tts_model(settings=None) -> str:
    return _setting(settings, "MINIMAX_CN_TTS_MODEL") or DEFAULT_TTS_MODEL


def tts_voice(settings=None) -> str:
    return _setting(settings, "MINIMAX_CN_TTS_VOICE") or DEFAULT_TTS_VOICE


def _hex_audio(payload: Any) -> bytes:
    if not isinstance(payload, dict):
        return b""
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    audio = data.get("audio") if isinstance(data, dict) else None
    if isinstance(audio, str) and audio.strip():
        try:
            return bytes.fromhex(audio.strip())
        except ValueError:
            return b""
    return b""


async def synthesize_minimax(
    text: str,
    *,
    api_key: str,
    settings=None,
    client: httpx.AsyncClient | None = None,
) -> bytes:
    group_id = _setting(settings, "MINIMAX_CN_GROUP_ID")
    url = tts_endpoint(settings)
    if group_id:
        joiner = "&" if "?" in url else "?"
        url = f"{url}{joiner}GroupId={group_id}"
    payload = {
        "model": tts_model(settings),
        "text": text,
        "stream": False,
        "language_boost": "Chinese",
        "output_format": "hex",
        "voice_setting": {"voice_id": tts_voice(settings), "speed": 1, "vol": 1, "pitch": 0},
        "audio_setting": {"sample_rate": 32000, "bitrate": 128000, "format": "mp3", "channel": 1},
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    owns = client is None
    http = client or httpx.AsyncClient(timeout=60.0)
    try:
        response = await http.post(url, headers=headers, json=payload)
        response.raise_for_status()
        body = response.json()
        base = body.get("base_resp") if isinstance(body, dict) else None
        if isinstance(base, dict) and int(base.get("status_code") or 0) != 0:
            return b""
        return _hex_audio(body)
    finally:
        if owns:
            await http.aclose()


async def synthesize_speech(
    text: str,
    *,
    settings=None,
    http_client: httpx.AsyncClient | None = None,
) -> dict:
    spoken = speakable_text(text)
    if not spoken:
        return {
            "success": False,
            "engine": "unavailable",
            "message": "没有可朗读的文字。",
            "fallback": "device",
        }
    if len(spoken) > MAX_TTS_CHARS:
        spoken = spoken[:MAX_TTS_CHARS]
    key = minimax_key(settings)
    if not key:
        return {
            "success": False,
            "engine": "unavailable",
            "message": "云端朗读尚未配置。将改用本机中文语音。",
            "fallback": "device",
            "text": spoken,
        }
    try:
        audio = await synthesize_minimax(spoken, api_key=key, settings=settings, client=http_client)
    except Exception:
        return {
            "success": False,
            "engine": "minimax-cn",
            "message": "云端朗读暂时失败。将改用本机中文语音。",
            "fallback": "device",
            "text": spoken,
        }
    if not audio:
        return {
            "success": False,
            "engine": "minimax-cn",
            "message": "云端朗读没有返回音频。将改用本机中文语音。",
            "fallback": "device",
            "text": spoken,
        }
    return {
        "success": True,
        "engine": "minimax-cn",
        "content_type": "audio/mpeg",
        "audio": audio,
        "text": spoken,
        "fallback": "device",
    }
