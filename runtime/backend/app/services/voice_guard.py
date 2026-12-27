"""云端语音接口的时长、大小与每日次数限制。不记录密钥。"""
from __future__ import annotations

import os
import struct
import threading
from datetime import date

MAX_AUDIO_BYTES = 8 * 1024 * 1024
MAX_AUDIO_SECONDS = 30.0
MAX_TTS_CHARS = 2000
DEFAULT_ASR_DAILY = 40
DEFAULT_TTS_DAILY = 80

_LOCK = threading.Lock()
_COUNTS: dict[tuple[str, str, str], int] = {}


def _int_env(name: str, default: int) -> int:
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return value if value > 0 else default


def asr_daily_limit() -> int:
    return _int_env("VOICE_ASR_DAILY_LIMIT", DEFAULT_ASR_DAILY)


def tts_daily_limit() -> int:
    return _int_env("VOICE_TTS_DAILY_LIMIT", DEFAULT_TTS_DAILY)


def wav_pcm_samples(blob: bytes) -> tuple[int, list[int]] | None:
    """读取 16-bit PCM WAV 的采样。不是这种 WAV 时返回 None。"""
    if len(blob) < 44 or blob[:4] != b"RIFF" or blob[8:12] != b"WAVE":
        return None
    offset = 12
    channels = bits = None
    data = b""
    while offset + 8 <= len(blob):
        chunk_id = blob[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", blob, offset + 4)[0]
        start = offset + 8
        end = min(len(blob), start + chunk_size)
        if chunk_id == b"fmt " and chunk_size >= 16 and start + 16 <= len(blob):
            channels = struct.unpack_from("<H", blob, start + 2)[0]
            bits = struct.unpack_from("<H", blob, start + 14)[0]
        elif chunk_id == b"data":
            data = blob[start:end]
            break
        offset = start + chunk_size + (chunk_size % 2)
    if channels != 1 or bits != 16 or len(data) < 2:
        return None
    count = len(data) // 2
    samples = list(struct.unpack_from("<" + "h" * count, data, 0))
    return bits, samples


def is_silent_wav(blob: bytes, *, peak_limit: int = 800, rms_limit: float = 250.0) -> bool:
    """静音或接近静音的 PCM WAV。无法解析时不当作静音，交给转写接口判断。"""
    parsed = wav_pcm_samples(blob)
    if parsed is None:
        return False
    _bits, samples = parsed
    if not samples:
        return True
    peak = max(abs(sample) for sample in samples)
    rms = (sum(sample * sample for sample in samples) / len(samples)) ** 0.5
    return peak <= peak_limit and rms <= rms_limit


def wav_duration_seconds(blob: bytes) -> float | None:
    """从 PCM WAV 头估算时长。不是 WAV 时返回 None，改由大小上限约束。"""
    if len(blob) < 44 or blob[:4] != b"RIFF" or blob[8:12] != b"WAVE":
        return None
    offset = 12
    channels = sample_rate = bits = None
    data_bytes = None
    while offset + 8 <= len(blob):
        chunk_id = blob[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", blob, offset + 4)[0]
        start = offset + 8
        if chunk_id == b"fmt " and chunk_size >= 16 and start + 16 <= len(blob):
            channels = struct.unpack_from("<H", blob, start + 2)[0]
            sample_rate = struct.unpack_from("<I", blob, start + 4)[0]
            bits = struct.unpack_from("<H", blob, start + 14)[0]
        elif chunk_id == b"data":
            data_bytes = chunk_size
            break
        offset = start + chunk_size + (chunk_size % 2)
    if not channels or not sample_rate or not bits or data_bytes is None:
        return None
    bytes_per_sec = sample_rate * channels * max(bits // 8, 1)
    if bytes_per_sec <= 0:
        return None
    return data_bytes / bytes_per_sec


def audio_limit_error(blob: bytes) -> str | None:
    if len(blob) > MAX_AUDIO_BYTES:
        return "录音过长，请缩短后再试，或改用键盘输入。"
    duration = wav_duration_seconds(blob)
    if duration is not None and duration > MAX_AUDIO_SECONDS + 0.4:
        return "单次语音不超过 30 秒。请缩短后再试，或改用键盘输入。"
    return None


def consume_daily(user_id: str, kind: str, *, today: date | None = None, limit: int | None = None) -> str | None:
    """未超限则计数并返回 None；超限返回中文说明。"""
    day = (today or date.today()).isoformat()
    cap = limit if limit is not None else (asr_daily_limit() if kind == "asr" else tts_daily_limit())
    key = (user_id or "anonymous", kind, day)
    with _LOCK:
        used = _COUNTS.get(key, 0)
        if used >= cap:
            action = "语音转写" if kind == "asr" else "语音播报"
            return f"今日{action}次数已用完。请明天再试，或改用键盘输入与屏幕阅读。"
        _COUNTS[key] = used + 1
    return None


def reset_daily_counts() -> None:
    with _LOCK:
        _COUNTS.clear()


def redact_secrets(text: str) -> str:
    """日志用：去掉疑似密钥片段，避免把密钥写进日志。"""
    cleaned = text or ""
    for marker in ("Bearer ", "api_key", "API_KEY", "Authorization"):
        if marker.lower() in cleaned.lower():
            return "[已隐藏敏感字段]"
    return cleaned
