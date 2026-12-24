from urllib.parse import urlparse
import uuid

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import constant_time_equal, decode_access_token
from app.models.business import Business, BusinessMember
from app.models.user import User

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _extract_origin(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")


def verify_csrf(request: Request, settings: Settings = Depends(get_settings)) -> None:
    """Protect cookie-authenticated state-changing endpoints against CSRF.

    API clients explicitly using `Authorization: Bearer` headers bypass cookie CSRF checks.
    """
    if request.method.upper() in SAFE_METHODS:
        return

    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        return

    has_auth_cookie = bool(
        request.cookies.get(settings.ACCESS_COOKIE_NAME)
        or request.cookies.get(settings.REFRESH_COOKIE_NAME)
    )
    if not has_auth_cookie:
        return

    allowed_origins = {o.rstrip("/") for o in settings.cors_origins_list}
    origin = _extract_origin(request.headers.get("Origin")) or _extract_origin(
        request.headers.get("Referer")
    )
    if origin and origin not in allowed_origins:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "CSRF_ORIGIN_MISMATCH", "message": "Request origin is not allowed."},
        )

    csrf_cookie = request.cookies.get(settings.CSRF_COOKIE_NAME)
    csrf_header = request.headers.get(settings.CSRF_HEADER_NAME)
    if not constant_time_equal(csrf_cookie, csrf_header):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "CSRF_INVALID", "message": "Missing or invalid CSRF token."},
        )


def _extract_access_token(request: Request, settings: Settings) -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip() or None
    return request.cookies.get(settings.ACCESS_COOKIE_NAME)


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    token = _extract_access_token(request, settings)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "NOT_AUTHENTICATED", "message": "Please sign in to continue."},
        )

    payload = decode_access_token(token, settings)
    try:
        user_id = uuid.UUID(str(payload.get("sub")))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Invalid user identifier in token."},
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "USER_INACTIVE", "message": "Account is unavailable."},
        )
    return user


def require_super_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.platform_role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Platform administrator access required."},
        )
    return current_user


def get_current_membership(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BusinessMember:
    """Resolve the active tenant membership strictly from the authenticated user.

    Optional `X-Business-Id` header allows users belonging to multiple businesses to
    select which one to act on, but membership is ALWAYS verified server-side.
    """
    requested_business_id = request.headers.get("X-Business-Id")
    stmt = (
        select(BusinessMember)
        .options(joinedload(BusinessMember.business).joinedload(Business.category))
        .where(
            BusinessMember.user_id == current_user.id,
            BusinessMember.is_active.is_(True),
        )
    )
    if requested_business_id:
        try:
            biz_uuid = uuid.UUID(requested_business_id.strip())
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_BUSINESS_ID", "message": "Invalid X-Business-Id header."},
            ) from exc
        stmt = stmt.where(BusinessMember.business_id == biz_uuid)
    else:
        stmt = stmt.order_by(BusinessMember.created_at.asc())

    membership = db.scalars(stmt).first()
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "BUSINESS_NOT_FOUND",
                "message": "No accessible business profile found for this account.",
            },
        )
    if membership.business.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "BUSINESS_SUSPENDED", "message": "This business account is suspended."},
        )
    return membership


def require_business_owner(
    membership: BusinessMember = Depends(get_current_membership),
) -> BusinessMember:
    if membership.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "OWNER_REQUIRED", "message": "Business owner permissions are required."},
        )
    return membership
