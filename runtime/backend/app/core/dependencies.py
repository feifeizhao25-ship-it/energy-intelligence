from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token_payload
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def _english_client(request: Request) -> bool:
    market = (request.headers.get("x-app-market") or request.headers.get("x-market") or "").strip().lower()
    if market in {"global", "intl", "international", "en"}:
        return True
    from app.config import settings
    return (getattr(settings, "APP_EDITION", "") or "").lower() == "global"


def _unauthorized(english: bool) -> HTTPException:
    detail = "Your session expired. Please sign in again." if english else "登录已失效，请重新登录"
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user_id(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> str:
    """校验签名、类型，并核对用户仍存在且 token_version 未变（注销/改密后旧令牌立即失效）。"""
    english = _english_client(request)
    payload = decode_token_payload(token)
    if not payload:
        raise _unauthorized(english)
    user_id = payload["sub"]
    current = await db.scalar(select(User.token_version).where(User.id == user_id))
    if current is None or int(payload.get("tv", 0) or 0) != int(current or 0):
        raise _unauthorized(english)
    return user_id
