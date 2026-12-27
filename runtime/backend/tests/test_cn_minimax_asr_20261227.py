"""2026-12-27 国内版默认中文语音识别走 MiniMax asr-1.0，GLM/DashScope 作为降级。"""
from __future__ import annotations

import pytest

from app.services.speech_audio import speech_wav
from app.services.voice_asr import (
    asr_fallback_chain,
    asr_provider,
    minimax_asr_endpoint,
    transcribe_audio,
    transcribe_with_minimax,
)
from app.services.voice_guard import reset_daily_counts


FAKE_MINIMAX_KEY = "test-minimax-key-not-real"


@pytest.fixture(autouse=True)
def _reset_voice_limits():
    reset_daily_counts()
    yield
    reset_daily_counts()


def _clear_asr_keys(monkeypatch):
    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "")


class _FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("upstream failed")

    def json(self):
        return self._payload


class _FakeClient:
    def __init__(self, payload=None, error=None):
        self.payload = payload or {"text": "江苏电价", "duration": 1.25}
        self.error = error
        self.calls = []

    async def post(self, url, headers=None, files=None, data=None):
        self.calls.append({"url": url, "headers": headers or {}, "files": files or {}, "data": data or {}})
        if self.error:
            raise self.error
        return _FakeResponse(self.payload)

    async def aclose(self):
        return None


def test_asr_provider_prefers_minimax_when_key_configured(monkeypatch):
    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: FAKE_MINIMAX_KEY)
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "glm-configured")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "dash-configured")
    assert asr_provider() == "minimax"
    assert asr_fallback_chain()[0] == "minimax"
    assert "glm" in asr_fallback_chain()
    assert "dashscope" in asr_fallback_chain()


def test_minimax_endpoint_supports_custom_base_url(monkeypatch):
    monkeypatch.setattr("app.services.voice_asr._setting", lambda settings, name, env_name=None: {
        "MINIMAX_CN_ASR_URL": "",
        "MINIMAX_CN_BASE_URL": "https://asr.example.cn",
    }.get(name, ""))
    assert minimax_asr_endpoint() == "https://asr.example.cn/v1/speech_to_text"


@pytest.mark.asyncio
async def test_minimax_request_uses_zh_header_and_asr_model():
    client = _FakeClient()
    text, duration = await transcribe_with_minimax(
        b"RIFF fake",
        filename="speech.wav",
        content_type="audio/wav",
        api_key=FAKE_MINIMAX_KEY,
        client=client,
    )
    assert text == "江苏电价"
    assert duration == 1.25
    call = client.calls[0]
    assert call["url"].endswith("/v1/speech_to_text")
    assert call["headers"]["Authorization"] == f"Bearer {FAKE_MINIMAX_KEY}"
    assert call["headers"]["language"] == "zh"
    assert call["data"]["model"] == "asr-1.0"
    assert "file" in call["files"]


@pytest.mark.asyncio
async def test_transcribe_audio_uses_minimax_by_default(monkeypatch):
    client = _FakeClient()
    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: FAKE_MINIMAX_KEY)
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "glm-configured")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "")
    result = await transcribe_audio(b"pcm-bytes", http_client=client)
    assert result["success"] is True
    assert result["text"] == "江苏电价"
    assert result["engine"] == "minimax"
    assert result["duration"] == 1.25
    dumped = str(result)
    assert FAKE_MINIMAX_KEY not in dumped
    assert "Bearer" not in dumped


@pytest.mark.asyncio
async def test_minimax_failure_falls_back_to_glm(monkeypatch):
    async def boom(*args, **kwargs):
        raise RuntimeError("minimax down")

    async def fake_glm(blob, **kwargs):
        return "降级识别成功"

    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: FAKE_MINIMAX_KEY)
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "glm-configured")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.transcribe_with_minimax", boom)
    monkeypatch.setattr("app.services.voice_asr.transcribe_with_glm", fake_glm)
    result = await transcribe_audio(b"pcm-bytes")
    assert result == {"success": True, "text": "降级识别成功", "engine": "glm"}
    assert FAKE_MINIMAX_KEY not in str(result)


def _silent_wav(sample_rate: int = 16000, seconds: float = 0.4) -> bytes:
    import struct

    samples = [0] * int(sample_rate * seconds)
    pcm = struct.pack("<" + "h" * len(samples), *samples)
    fmt = struct.pack("<HHIIHH", 1, 1, sample_rate, sample_rate * 2, 2, 16)
    data = b"data" + struct.pack("<I", len(pcm)) + pcm
    body = b"fmt " + struct.pack("<I", 16) + fmt + data
    return b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WAVE" + body


@pytest.mark.asyncio
async def test_silent_wav_does_not_fall_back_from_minimax_to_glm(monkeypatch):
    called = {"minimax": 0, "glm": 0}

    async def fake_minimax(*args, **kwargs):
        called["minimax"] += 1
        return "", None

    async def fake_glm(*args, **kwargs):
        called["glm"] += 1
        return "不该走到这里"

    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: FAKE_MINIMAX_KEY)
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "glm-configured")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.transcribe_with_minimax", fake_minimax)
    monkeypatch.setattr("app.services.voice_asr.transcribe_with_glm", fake_glm)
    result = await transcribe_audio(_silent_wav(), filename="speech.wav")
    assert result["success"] is False
    assert result["message"] == "未检测到有效语音，请重试"
    assert called == {"minimax": 0, "glm": 0}
    assert FAKE_MINIMAX_KEY not in str(result)


@pytest.mark.asyncio
async def test_minimax_empty_transcript_does_not_call_glm(monkeypatch):
    called = {"glm": 0}

    async def empty_minimax(*args, **kwargs):
        return "", 0.8

    async def fake_glm(*args, **kwargs):
        called["glm"] += 1
        return "不该走到这里"

    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: FAKE_MINIMAX_KEY)
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "glm-configured")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.transcribe_with_minimax", empty_minimax)
    monkeypatch.setattr("app.services.voice_asr.transcribe_with_glm", fake_glm)
    result = await transcribe_audio(b"pcm-bytes")
    assert result["success"] is False
    assert result["engine"] == "minimax"
    assert result["message"] == "未检测到有效语音，请重试"
    assert called["glm"] == 0


@pytest.mark.asyncio
async def test_empty_recording_still_rejected_before_minimax(monkeypatch):
    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: FAKE_MINIMAX_KEY)
    result = await transcribe_audio(b"")
    assert result["success"] is False
    assert "没有收到录音" in result["message"]
    assert FAKE_MINIMAX_KEY not in str(result)


@pytest.mark.asyncio
async def test_oversize_audio_still_rejected(monkeypatch):
    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: FAKE_MINIMAX_KEY)
    too_big = b"RIFF" + b"\x00" * (8 * 1024 * 1024)
    result = await transcribe_audio(too_big, filename="speech.wav")
    assert result["success"] is False
    assert "过长" in result["message"]


@pytest.mark.asyncio
async def test_voice_asr_requires_auth_with_minimax_configured(client, monkeypatch):
    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: FAKE_MINIMAX_KEY)
    wav = speech_wav("光伏电站")
    denied = await client.post("/api/v1/voice/asr", files={"file": ("speech.wav", wav, "audio/wav")})
    assert denied.status_code == 401
    assert FAKE_MINIMAX_KEY not in denied.text


@pytest.mark.asyncio
async def test_without_any_engine_mentions_minimax_and_keyboard(monkeypatch):
    _clear_asr_keys(monkeypatch)
    result = await transcribe_audio(b"RIFF fake audio", filename="speech.wav")
    assert result["success"] is False
    assert "键盘" in result["message"]
    assert "MINIMAX_CN_API_KEY" in result["message"]
