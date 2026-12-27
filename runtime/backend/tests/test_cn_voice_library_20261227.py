"""2026-12-27 国内版：语音降级、朗读清洗、文献待审核与审核发布。"""
from __future__ import annotations

from datetime import date

import pytest

from app.library import admin_review, store
from app.services.speech_audio import speech_wav
from app.services.voice_asr import asr_provider, transcribe_audio
from app.services.voice_guard import audio_limit_error, consume_daily, redact_secrets, reset_daily_counts, wav_duration_seconds
from app.services.voice_text import speakable_text
from app.services.voice_tts import synthesize_speech


@pytest.fixture(autouse=True)
def _reset_voice_limits():
    reset_daily_counts()
    yield
    reset_daily_counts()


def test_speakable_text_strips_markdown_and_citations():
    spoken = speakable_text("### 结论\n**8.5%** 见 [依据](https://example.com) [1]")
    assert spoken == "结论 8.5% 见 依据"
    assert "#" not in spoken and "*" not in spoken
    noisy = "![" * 400
    assert speakable_text(noisy + " 光伏") == noisy + " 光伏"


def test_wav_duration_and_size_limits():
    wav = speech_wav("光伏电站")
    duration = wav_duration_seconds(wav)
    assert duration is not None and duration < 30
    assert audio_limit_error(wav) is None
    too_big = b"RIFF" + b"\x00" * (8 * 1024 * 1024)
    assert "过长" in (audio_limit_error(too_big) or "")


def test_daily_limit_blocks_after_quota():
    assert consume_daily("u1", "asr", today=date(2026, 12, 27), limit=1) is None
    blocked = consume_daily("u1", "asr", today=date(2026, 12, 27), limit=1)
    assert blocked and "次数已用完" in blocked


def test_redact_secrets_hides_keys():
    assert "sk-" not in redact_secrets("Authorization: Bearer sk-secret")
    assert "已隐藏" in redact_secrets("Authorization: Bearer sk-secret")


@pytest.mark.asyncio
async def test_asr_prefers_glm_when_configured(monkeypatch):
    async def fake_glm(blob, **kwargs):
        assert blob == b"pcm-bytes"
        return "江苏电价"

    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "configured")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.transcribe_with_glm", fake_glm)
    assert asr_provider() == "glm"
    result = await transcribe_audio(b"pcm-bytes")
    assert result == {"success": True, "text": "江苏电价", "engine": "glm"}


@pytest.mark.asyncio
async def test_asr_without_any_engine_mentions_keys_and_keyboard(monkeypatch):
    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "")
    result = await transcribe_audio(b"RIFF fake audio", filename="speech.wav")
    assert result["success"] is False
    assert "键盘" in result["message"]
    assert "GLM_API_KEY" in result["message"] or "语音转写" in result["message"]


@pytest.mark.asyncio
async def test_tts_without_key_asks_device_fallback(monkeypatch):
    monkeypatch.setattr("app.services.voice_tts.minimax_key", lambda settings=None: "")
    result = await synthesize_speech("### 结论\n**可以并网**")
    assert result["success"] is False
    assert result["fallback"] == "device"
    assert "本机" in result["message"]
    assert result["text"] == "结论 可以并网"


@pytest.mark.asyncio
async def test_voice_tts_requires_auth(client):
    denied = await client.post("/api/v1/voice/tts", json={"text": "光伏电站"})
    assert denied.status_code == 401


@pytest.mark.asyncio
async def test_voice_asr_daily_limit_on_endpoint(client, auth_headers, monkeypatch):
    monkeypatch.setenv("VOICE_ASR_DAILY_LIMIT", "1")
    wav = speech_wav("光伏电站")
    first = await client.post("/api/v1/voice/asr", headers=auth_headers, files={"file": ("speech.wav", wav, "audio/wav")})
    assert first.status_code == 200
    second = await client.post("/api/v1/voice/asr", headers=auth_headers, files={"file": ("speech.wav", wav, "audio/wav")})
    assert second.status_code == 200
    assert second.json()["success"] is False
    assert "次数已用完" in second.json()["message"]


def test_new_staged_entries_stay_pending_and_hidden():
    staged = {e["id"]: e for e in store.load_staged("cn")}
    ids = [f"en-lib-s{n}" for n in list(range(18, 25)) + list(range(26, 29))]
    for eid in ids:
        entry = staged[eid]
        assert entry["review_status"] == "待审核"
        assert entry["source"]["url"].startswith("https://")
        assert entry["source"]["publisher"]
        assert not entry.get("reviewer")
    visible = {e["id"] for e in store.annotated("cn", date(2026, 12, 27), include_hidden=True)}
    assert not visible & set(ids)
    topics = " ".join(staged[eid]["title"] + staged[eid]["summary"] for eid in ids)
    for word in ("氢能", "抽水蓄能", "新型储能", "绿证", "自愿减排", "沙戈荒", "风电", "光伏", "IRENA", "IEA"):
        assert word in topics


def test_admin_review_approve_and_reject(tmp_path, monkeypatch):
    monkeypatch.setenv("ENERGY_LIBRARY_DIR", str(tmp_path / "lib"))
    monkeypatch.setenv("POLICY_REVIEWERS", "reviewer-1")
    pending = admin_review.pending_items("cn")
    assert any(item["id"] == "en-lib-s18" for item in pending)
    approved = admin_review.approve_entry("cn", "en-lib-s18", "审核员甲", actor_id="reviewer-1")
    assert approved["review_status"] == "已审核"
    visible = {e["id"] for e in store.annotated("cn", date.today())}
    assert "en-lib-s18" in visible
    rejected = admin_review.reject_entry("cn", "en-lib-s19", "审核员甲", "出处待复核", actor_id="reviewer-1")
    assert rejected["review_status"] == "已退回"
    pending_after = {item["id"] for item in admin_review.pending_items("cn")}
    assert "en-lib-s19" not in pending_after
    assert "en-lib-s18" not in pending_after


def test_admin_review_refuses_empty_allowlist(tmp_path, monkeypatch):
    monkeypatch.setenv("ENERGY_LIBRARY_DIR", str(tmp_path / "lib"))
    monkeypatch.delenv("POLICY_REVIEWERS", raising=False)
    with pytest.raises(admin_review.AdminReviewError):
        admin_review.approve_entry("cn", "en-lib-s18", "审核员甲", actor_id="reviewer-1")


@pytest.mark.asyncio
async def test_admin_pending_endpoint_hides_from_ordinary_user(client, auth_headers, monkeypatch):
    monkeypatch.setenv("POLICY_REVIEWERS", "")
    denied = await client.get("/api/v1/library/admin/pending", headers=auth_headers)
    assert denied.status_code == 404
    anonymous = await client.get("/api/v1/library/admin/pending")
    assert anonymous.status_code == 401
