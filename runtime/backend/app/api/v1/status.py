"""公开服务状态。只返回是否已配置，不返回密钥。"""

import os

from fastapi import APIRouter, Request

from app.core.market import request_market

from app.config import settings
from app.services.language_guard import snapshot as language_guard_snapshot
from app.services.status_heartbeat import heartbeat_level, read_heartbeat
from app.services.wechat_pay_service import WechatPayError, read_config

router = APIRouter()


@router.get("/status")
async def public_status(request: Request):
    try:
        wechat = read_config() is not None
    except WechatPayError:
        wechat = False
    heartbeat = read_heartbeat()
    level = heartbeat_level(heartbeat)
    notes = {
        "ok": "心跳在两日确认窗口内。",
        "escalate": "心跳超过两日未确认，应升级通知。",
        "missing": "还没有心跳记录。",
    }
    if request_market(request) == "global":  # G-I1: no Chinese text for the international app
        notes = {
            "ok": "Heartbeat confirmed within the two-day window.",
            "escalate": "Heartbeat not confirmed for over two days; escalate.",
            "missing": "No heartbeat recorded yet.",
        }
    return {
        "api": "ok",
        "payments": {
            "alipay_configured": bool(settings.ALIPAY_APP_ID and settings.ALIPAY_PRIVATE_KEY and settings.ALIPAY_PUBLIC_KEY),
            "wechat_configured": wechat,
        },
        "sms_configured": bool(os.environ.get("ALIYUN_SMS_ACCESS_KEY_ID") and os.environ.get("ALIYUN_SMS_ACCESS_KEY_SECRET") and os.environ.get("ALIYUN_SMS_TEMPLATE_CODE")),
        "domestic_model_configured": bool(settings.DEEPSEEK_API_KEY or os.environ.get("NENGJIAN_DEEPSEEK_API_KEY")),
        "language_guard": language_guard_snapshot(),
        "heartbeat": {"level": level, "last_seen": heartbeat.get("lastSeen"), "note": notes[level]},
    }
