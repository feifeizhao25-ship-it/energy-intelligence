# NOTE: This auth module is NOT currently mounted in app.main.py.
# The active auth endpoints are in app.routers.auth (mounted at /api/v1).
# This file is kept for future migration/reference.

from typing import Dict, List, Optional, Type, Union
"""Auth API — real implementation with SQLAlchemy."""
import hashlib
import os
import secrets
import uuid
import time
import logging

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
import httpx
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# ── Brute-force protection (Redis-backed, works across workers) ───────────────
from app.redis_client import redis_client as _auth_redis
_MAX_ATTEMPTS = 5          # max failed logins
_WINDOW_SECONDS = 300      # within 5 minutes
_LOCKOUT_SECONDS = 900     # locked out for 15 minutes

def _brute_key(ip: str) -> str:
    return f"bf:{ip}"

async def _check_brute_force(ip: str) -> None:
    """Raise 429 if the IP has too many recent failed login attempts."""
    key = _brute_key(ip)
    try:
        count = await _auth_redis.get(key)
        if count and int(count) >= _MAX_ATTEMPTS:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="请求过于频繁，请稍后重试",
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.warning("Redis unavailable during brute-force check: %s", e)  # degrade gracefully

async def _record_failed_attempt(ip: str) -> None:
    key = _brute_key(ip)
    try:
        pipe = _auth_redis.pipeline()
        pipe.incr(key)
        pipe.expire(key, _WINDOW_SECONDS)
        await pipe.execute()
    except Exception as e:
        logger.warning("Redis pipeline failed during failed-attempt recording: %s", e)

async def _clear_attempts(ip: str) -> None:
    try:
        await _auth_redis.delete(_brute_key(ip))
    except Exception as e:
        logger.warning("Redis delete failed during attempt cleanup: %s", e)

from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token, decode_token_payload
from app.core.dependencies import get_current_user_id
from app.models.user import User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, MagicLinkRequest, MagicLinkVerifyRequest
from app.schemas.common import SuccessResponse
from app.utils.response import success
from app.utils.error_codes import ErrorCode
from app.services.signup_source import public_options as signup_source_options, record_signup_source

router = APIRouter(prefix="/auth")


@router.post("/register", response_model=SuccessResponse[TokenResponse], status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register new user account."""
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == body.email))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=ErrorCode.E4003.message,
        )

    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    user = User(
        id=user_id,
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
        company=getattr(body, 'company', None),
        role=getattr(body, 'role', None),
        country=getattr(body, 'country', None),
        market=body.market,
        plan="free",
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    # 注册来源题：只对国内新账号、开关打开时记一次枚举代码；失败不影响注册
    await record_signup_source(db, user_id, body.signup_source, body.market)
    from app.services.personal_workbench import ROLES, TECHS

    chosen_role = body.role if body.role in ROLES else None
    chosen_tech = [item for item in (body.tech_focus or []) if item in TECHS]
    if chosen_role or chosen_tech:
        prefs = {}
        if chosen_role:
            prefs["role"] = chosen_role
        if chosen_tech:
            prefs["tech_focus"] = chosen_tech
        user.usage_quota = {"home_personalization": prefs}

    access_token = create_access_token(subject=user_id)
    refresh_token = create_refresh_token(subject=user_id)
    return success(data=TokenResponse(access_token=access_token, refresh_token=refresh_token))


@router.post("/login", response_model=SuccessResponse[TokenResponse])
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Authenticate user with email and password."""
    client_ip = request.client.host if request.client else "unknown"
    await _check_brute_force(client_ip)

    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        await _record_failed_attempt(client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorCode.E2004.message,
        )

    await _clear_attempts(client_ip)  # reset on successful login
    access_token, refresh_token = _replace_session(user)
    return success(data=TokenResponse(access_token=access_token, refresh_token=refresh_token))


@router.post("/magic-link", status_code=202)
async def magic_link(body: MagicLinkRequest, db: AsyncSession = Depends(get_db)):
    """Send passwordless magic link to email.
    
    Generates a short-lived signed token. In production, this token
    should be sent via email (SendGrid/AWS SES).
    """
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if not user:
        # Always return success to prevent email enumeration
        return success(data={"message": "If the email exists, a magic link has been sent"})
    
    code = secrets.token_urlsafe(24)
    await _save_magic(code, str(user.id))
    try:
        from app.services.notification_service import notification_service
        await notification_service.send_email(
            to=user.email, template="password_reset",
            template_vars={"code": code, "expire": "15"}
        )
    except Exception as e:
        logger.warning("Email delivery failed for password reset: %s", e)  # non-blocking
    return success(data={"message": "If the email exists, a magic link has been sent"})


_memory_magic: dict[str, tuple[str, float]] = {}


def _magic_key(code: str) -> str:
    digest = hashlib.sha256(code.encode()).hexdigest()
    return f"magic:{digest}"


async def _save_magic(code: str, user_id: str) -> None:
    key = _magic_key(code)
    try:
        await _auth_redis.set(key, user_id, ex=15 * 60)
    except Exception:
        _memory_magic[key] = (user_id, time.time() + 15 * 60)


async def _take_magic(code: str) -> Optional[str]:
    key = _magic_key(code)
    try:
        user_id = await _auth_redis.get(key)
        if user_id:
            await _auth_redis.delete(key)
            return str(user_id)
    except Exception:
        logger.warning("magic-link store is unavailable; using the in-process copy")
    row = _memory_magic.pop(key, None)
    if not row or row[1] < time.time():
        return None
    return row[0]


def _replace_session(user: User) -> tuple[str, str]:
    """A new sign-in replaces older sessions. Refresh does not."""
    user.token_version = int(user.token_version or 0) + 1
    version = int(user.token_version)
    return (
        create_access_token(subject=str(user.id), token_version=version),
        create_refresh_token(subject=str(user.id), token_version=version),
    )


@router.post("/magic-link/verify")
async def verify_magic_link(body: MagicLinkVerifyRequest, db: AsyncSession = Depends(get_db)):
    """One-time code from the email. Success replaces any session that was already open."""
    code = (body.token or "").strip()
    user_id = await _take_magic(code) if code else None
    user = await db.scalar(select(User).where(User.id == str(user_id))) if user_id else None
    if user is None:
        raise HTTPException(status_code=401, detail="This sign-in link is invalid or already used.")
    access_token, refresh_token = _replace_session(user)
    return success(data=TokenResponse(access_token=access_token, refresh_token=refresh_token))


@router.post("/google")
async def google_oauth(code: str, db: AsyncSession = Depends(get_db)):
    """OAuth2 login with Google.
    
    Exchanges authorization code for access token,
    fetches user profile, and creates or links existing user.
    """
    from app.config import settings
    
    # 1. Exchange code for access token
    try:
        token_data = {
            'code': code,
            'client_id': getattr(settings, 'GOOGLE_CLIENT_ID', ''),
            'client_secret': getattr(settings, 'GOOGLE_CLIENT_SECRET', ''),
            'redirect_uri': getattr(settings, 'GOOGLE_REDIRECT_URI', 'http://localhost:3000/auth/google/callback'),
            'grant_type': 'authorization_code',
        }
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            response = await client.post('https://oauth2.googleapis.com/token', data=token_data)
            response.raise_for_status()
            token_response = response.json()
        access_token = token_response.get('access_token')
        if not access_token:
            raise HTTPException(status_code=400, detail="Google 授权码交换失败")
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Google token exchange failed: %s", exc)
        raise HTTPException(status_code=400, detail="Google 令牌交换失败") from exc
    
    # 2. Fetch user profile
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            response = await client.get(
                'https://www.googleapis.com/oauth2/v2/userinfo',
                headers={'Authorization': f'Bearer {access_token}'},
            )
            response.raise_for_status()
            profile = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Google profile request failed: %s", exc)
        raise HTTPException(status_code=400, detail="获取 Google 用户资料失败") from exc
    
    google_id = profile.get('id')
    email = profile.get('email')
    name = profile.get('name', email)
    
    if not google_id or not email:
        raise HTTPException(status_code=400, detail="Google 用户资料无效")
    
    # 3. Find or create user
    result = await db.execute(select(User).where(User.google_id == google_id))
    user = result.scalar_one_or_none()
    
    if not user:
        # Try to link by email
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user:
            user.google_id = google_id
        else:
            # Create new user
            user_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc)
            user = User(
                id=user_id,
                name=name,
                email=email,
                google_id=google_id,
                market="global",
                plan="free",
                created_at=now,
                updated_at=now,
            )
            db.add(user)
    
    await db.flush()
    await db.refresh(user)

    access_token, refresh_token = _replace_session(user)
    return success(data=TokenResponse(access_token=access_token, refresh_token=refresh_token))


@router.post("/refresh", response_model=SuccessResponse[TokenResponse])
async def refresh_token(refresh_token: str, db: AsyncSession = Depends(get_db)):
    """Refresh access token using refresh token."""
    try:
        # Same key/algorithm selection as access tokens (RS256 public key when
        # configured, else HS256); rejects anything whose type is not "refresh".
        payload = decode_token_payload(refresh_token, expected_type="refresh")
        if not payload:
            raise HTTPException(status_code=401, detail=ErrorCode.E2003.message)
        user_id = payload["sub"]
        # Verify user still exists and the token has not been revoked
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user or int(payload.get("tv", 0) or 0) != int(getattr(user, "token_version", 0) or 0):
            raise HTTPException(status_code=401, detail=ErrorCode.E2008.message)
    except Exception as e:
        logger.warning("Refresh token processing failed: %s", e)
        raise HTTPException(status_code=401, detail=ErrorCode.E2003.message)

    new_access = create_access_token(subject=user_id, token_version=getattr(user, "token_version", 0) or 0)
    return success(data=TokenResponse(access_token=new_access, refresh_token=refresh_token))


# ============================================
# Forgot Password
# ============================================

_VERIFICATION_CODE_TTL = 300  # 5 minutes

@router.post("/forgot-password/send-code", status_code=200)
async def forgot_password_send_code(body: dict, db: AsyncSession = Depends(get_db)):
    """Send verification code for password reset."""
    phone = body.get("phone", "").strip()
    if not phone:
        raise HTTPException(status_code=400, detail=ErrorCode.E1002.message)
    
    # Check user exists
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    if not user:
        # Don't reveal whether user exists
        return success(data={"message": "If the phone is registered, a code will be sent"})
    
    # Generate 6-digit code
    import secrets
    code = f"{secrets.randbelow(900000) + 100000}"
    try:
        await _auth_redis.setex(f"vc:{phone}", _VERIFICATION_CODE_TTL, code)
    except Exception as e:
        logger.warning("Redis unavailable during verification code storage: %s", e)  # still return success to avoid enumeration
    
    # Send SMS via notification service
    try:
        from app.services.notification_service import notification_service
        await notification_service.send_sms(
            phone=phone, template="password_reset",
            template_vars={"code": code, "expire": "5"}
        )
    except Exception as e:
        logger.warning("SMS delivery failed for verification code: %s", e)  # non-blocking

    # 仅在开发环境记录验证码（安全：不返回给客户端）
    from app.config import settings
    if settings.is_development:
        import logging
        logging.getLogger(__name__).info("[DEV] Verification code generated; inspect the configured SMS sandbox")

    return success(data={"message": "Verification code sent"})


@router.post("/forgot-password/reset", status_code=200)
async def forgot_password_reset(body: dict, db: AsyncSession = Depends(get_db)):
    """Reset password using verification code."""
    phone = body.get("phone", "").strip()
    code = body.get("code", "").strip()
    new_password = body.get("new_password", "")
    
    if not phone or not code or not new_password:
        raise HTTPException(status_code=400, detail=ErrorCode.E1002.message)
    if len(new_password) < 8:
        raise HTTPException(status_code=400, detail="密码至少需要 8 位")
    
    # Verify code
    stored_code = None
    try:
        stored_code = await _auth_redis.get(f"vc:{phone}")
    except Exception as e:
        logger.warning("Redis unavailable during verification code retrieval: %s", e)
    if not stored_code or stored_code != code:
        raise HTTPException(status_code=400, detail=ErrorCode.E2005.message)
    
    # Find user and update password
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail=ErrorCode.E4001.message)
    
    from passlib.context import CryptContext
    pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
    user.password_hash = pwd_ctx.hash(new_password)
    user.token_version = (user.token_version or 0) + 1  # 改密后所有旧令牌失效
    user.updated_at = datetime.now(timezone.utc)
    
    # Clean up used code
    try:
        await _auth_redis.delete(f"vc:{phone}")
    except Exception as e:
        logger.warning("Redis delete failed during verification code cleanup: %s", e)
    
    await db.flush()
    return success(data={"message": "Password reset successfully"})


class SmsLoginBody(BaseModel):
    phone: str
    consent: bool
    code: str | None = None
    # 国内版注册来源题（可跳过）：只在这次登录新建账号时记录；只认枚举代码
    signup_source: str | None = Field(None, max_length=32)


@router.get("/signup-source")
async def signup_source():
    """注册来源题「从哪知道我们」的选项。开关关闭时 enabled=false、options 为空。不读任何用户信息。"""
    return signup_source_options()


_sms_codes: dict[str, str] = {}


async def _save_sms_code(phone: str, code: str) -> None:
    from app.config import settings
    try:
        await _auth_redis.set(f"sms-login:{phone}", code, ex=300)
        return
    except Exception as exc:
        if (os.environ.get("ENVIRONMENT") or settings.ENVIRONMENT) == "production":
            logger.warning("验证码未能写入: %s", exc)
            raise HTTPException(status_code=503, detail="验证码暂时无法保存") from exc
        _sms_codes[phone] = code


async def _read_sms_code(phone: str) -> str | None:
    from app.config import settings
    try:
        stored = await _auth_redis.get(f"sms-login:{phone}")
        if isinstance(stored, bytes):
            stored = stored.decode()
        if stored:
            return str(stored)
    except Exception as exc:
        if (os.environ.get("ENVIRONMENT") or settings.ENVIRONMENT) == "production":
            logger.warning("验证码未能读取: %s", exc)
            raise HTTPException(status_code=503, detail="验证码暂时无法校验") from exc
    return _sms_codes.get(phone)


async def _drop_sms_code(phone: str) -> None:
    _sms_codes.pop(phone, None)
    try:
        await _auth_redis.delete(f"sms-login:{phone}")
    except Exception:
        logger.warning("已使用的验证码未能从缓存删除")


def _sms_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("86") and len(digits) == 13:
        digits = digits[2:]
    if len(digits) != 11 or not digits.startswith("1"):
        raise HTTPException(status_code=400, detail="请输入有效的手机号")
    return digits


@router.post("/sms/send")
async def sms_send(body: SmsLoginBody):
    if body.consent is not True:
        raise HTTPException(status_code=400, detail="需要同意接收验证码")
    phone = _sms_phone(body.phone)
    from app.services.sms_aliyun import deliver_sms, sms_mode
    if sms_mode() == "unconfigured":
        raise HTTPException(status_code=503, detail={"code": "SMS_NOT_CONFIGURED", "message": "短信服务未配置"})
    import secrets as _secrets
    code = f"{_secrets.randbelow(1_000_000):06d}"
    await _save_sms_code(phone, code)
    delivered = await deliver_sms(phone, code)
    if not delivered.get("ok"):
        await _drop_sms_code(phone)
        raise HTTPException(status_code=503, detail={"code": "SMS_NOT_CONFIGURED", "message": "短信服务未配置"})
    payload = {"sent": True}
    if delivered.get("dev_code"):
        payload["dev_code"] = delivered["dev_code"]
    return success(data=payload)


@router.post("/sms/login", response_model=SuccessResponse[TokenResponse])
async def sms_login(body: SmsLoginBody, db: AsyncSession = Depends(get_db)):
    if body.consent is not True:
        raise HTTPException(status_code=400, detail="需要同意接收验证码")
    phone = _sms_phone(body.phone)
    submitted = (body.code or "").strip()
    if not submitted:
        raise HTTPException(status_code=400, detail="请填写验证码")
    stored = await _read_sms_code(phone)
    if not stored or len(stored) != len(submitted) or not secrets.compare_digest(stored, submitted):
        raise HTTPException(status_code=401, detail="验证码不正确或已过期")
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    if user is None:
        now = datetime.now(timezone.utc)
        user = User(
            id=str(uuid.uuid4()),
            phone=phone,
            name="手机用户",
            password_hash=hash_password(secrets.token_urlsafe(24)),
            market="cn",
            plan="free",
            created_at=now,
            updated_at=now,
        )
        db.add(user)
        await db.flush()
        await record_signup_source(db, user.id, body.signup_source, user.market)
    await _drop_sms_code(phone)
    access_token, refresh_token = _replace_session(user)
    return success(data=TokenResponse(access_token=access_token, refresh_token=refresh_token))
