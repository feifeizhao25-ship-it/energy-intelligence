"""TTS and ASR. Both return real audio or a transcript. Neither is a 404."""
from __future__ import annotations

import base64
import time
import uuid

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user_id
from app.core.market import request_market
from app.services.speech_audio import speech_wav
from app.services.voice_asr import transcribe_audio

router = APIRouter()
_CLIPS: dict[str, bytes] = {}


class TtsIn(BaseModel):
    text: str = Field(default="", max_length=400)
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
    # 国内版失败时给出中文说明，客户端据此展示重试。
    if request_market(request) == "global" and not result.get("message"):
        result["message"] = "Speech recognition is unavailable for this recording."
    return result
