"""TTS and ASR. Both return real audio or a transcript. Neither is a 404."""
from __future__ import annotations

import base64
import time
import uuid

import os

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user_id
from app.core.market import request_market
from app.services.speech_audio import speech_wav
from app.services.voice_asr import transcribe_audio
from app.services.voice_guard import consume_daily
from app.services.voice_tts import synthesize_speech

router = APIRouter()
_CLIPS: dict[str, bytes] = {}


class TtsIn(BaseModel):
    text: str = Field(default="", max_length=400)
    voice: str | None = None


class VoiceTtsIn(BaseModel):
    text: str = Field(default="", max_length=4000)
    voice: str | None = None


def _store(wav: bytes) -> str:
    clip_id = uuid.uuid4().hex
    if len(_CLIPS) > 32:
        _CLIPS.pop(next(iter(_CLIPS)))
    _CLIPS[clip_id] = wav
    return clip_id


@router.post("/fal/tts")
async def synthesize(body: TtsIn, request: Request):
    started = time.perf_counter()
    text = body.text.strip()
    market = request_market(request)
    if market != "global":
        return {
            "success": False,
            "error": {
                "code": "unsupported",
                "message": "国内版朗读使用本机语音，不提供正弦音，也不把正弦音当作人声朗读结果。",
            },
        }
    if not text:
        message = "Text is required." if market == "global" else "请提供要朗读的文字。"
        return {"success": False, "error": {"code": "empty", "message": message}}
    wav = speech_wav(text)
    clip_id = _store(wav)
    elapsed = round(time.perf_counter() - started, 4)
    payload = {
        "audio_url": f"/api/v1/fal/tts/audio/{clip_id}",
        "audio_base64": base64.b64encode(wav).decode("ascii"),
        "content_type": "audio/wav",
        "model_name": "local-pcm-v1",
        "duration_estimate_s": round(max(len(text), 1) * 0.057, 2),
        "elapsed_s": elapsed,
    }
    return {"success": True, "data": payload, **payload}


@router.get("/fal/tts/audio/{clip_id}")
async def audio_file(clip_id: str):
    wav = _CLIPS.get(clip_id)
    if not wav:
        return Response(status_code=404, content=b"", media_type="audio/wav")
    return Response(content=wav, media_type="audio/wav")


@router.post("/voice/asr")
async def transcribe(
    request: Request,
    file: UploadFile | None = File(default=None),
    transcript: str = Form(default=""),
    user_id: str = Depends(get_current_user_id),
):
    limited = consume_daily(user_id, "asr")
    if limited:
        return {"success": False, "text": "", "engine": "limited", "message": limited, "retry": False}
    blob = await file.read() if file is not None else b""
    filename = (file.filename if file is not None else None) or "speech.wav"
    content_type = (file.content_type if file is not None else None) or "audio/wav"
    result = await transcribe_audio(
        blob,
        filename=filename,
        content_type=content_type,
        hinted=transcript,
    )
    if result.get("success") and result.get("text"):
        return result
    if request_market(request) == "global" and not result.get("message"):
        result["message"] = "Speech recognition is unavailable for this recording."
    return result


@router.post("/voice/tts")
async def speak(
    body: VoiceTtsIn,
    request: Request,
    user_id: str = Depends(get_current_user_id),
):
    limited = consume_daily(user_id, "tts")
    if limited:
        return {
            "success": False,
            "engine": "limited",
            "message": limited,
            "fallback": "device",
        }
    result = await synthesize_speech(body.text)
    audio = result.pop("audio", b"")
    if result.get("success") and audio:
        result["audio_base64"] = base64.b64encode(audio).decode("ascii")
        result["content_type"] = result.get("content_type") or "audio/mpeg"
    if request_market(request) == "global" and not result.get("success") and not result.get("message"):
        result["message"] = "Cloud speech is unavailable. Use the device voice."
    return result


def _internal_ok(token: str | None) -> None:
    expected = os.environ.get("NENGJIAN_INTERNAL_TOKEN", "")
    if not expected:
        if os.environ.get("ENVIRONMENT", "development") in {"development", "test"}:
            return
        raise HTTPException(status_code=401, detail="内部令牌未配置")
    if token != expected:
        raise HTTPException(status_code=401, detail="未授权")


@router.post("/voice/internal/asr")
async def transcribe_internal(
    request: Request,
    file: UploadFile | None = File(default=None),
    transcript: str = Form(default=""),
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
    x_voice_user: str | None = Header(default=None, alias="X-Voice-User"),
):
    _internal_ok(x_internal_token)
    user_id = (x_voice_user or "web-cn").strip() or "web-cn"
    limited = consume_daily(user_id, "asr")
    if limited:
        return {"success": False, "text": "", "engine": "limited", "message": limited, "retry": False}
    blob = await file.read() if file is not None else b""
    filename = (file.filename if file is not None else None) or "speech.wav"
    content_type = (file.content_type if file is not None else None) or "audio/wav"
    return await transcribe_audio(blob, filename=filename, content_type=content_type, hinted=transcript)


@router.post("/voice/internal/tts")
async def speak_internal(
    body: VoiceTtsIn,
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
    x_voice_user: str | None = Header(default=None, alias="X-Voice-User"),
):
    _internal_ok(x_internal_token)
    user_id = (x_voice_user or "web-cn").strip() or "web-cn"
    limited = consume_daily(user_id, "tts")
    if limited:
        return {"success": False, "engine": "limited", "message": limited, "fallback": "device"}
    result = await synthesize_speech(body.text)
    audio = result.pop("audio", b"")
    if result.get("success") and audio:
        result["audio_base64"] = base64.b64encode(audio).decode("ascii")
        result["content_type"] = result.get("content_type") or "audio/mpeg"
    return result
