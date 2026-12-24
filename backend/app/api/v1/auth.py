from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, verify_csrf
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.rate_limit import enforce_auth_rate_limit
from app.core.security import (
    clear_auth_cookies,
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    set_auth_cookies,
    verify_password,
)
from app.models.business import BusinessMember
from app.models.user import AuthToken, User, UserSession
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MeResponse,
    MembershipSummary,
    RegisterRequest,
    ResetPasswordRequest,
    UpdateLanguageRequest,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.audit import record_audit_event
from app.services.email import send_password_reset_email, send_verification_email

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _issue_session_cookies(
    *,
    db: Session,
    user: User,
    request: Request,
    response: Response,
    settings: Settings,
    replaces_session: UserSession | None = None,
) -> UserSession:
    raw_refresh = generate_opaque_token(48)
    raw_csrf = generate_opaque_token(32)
    now = datetime.now(timezone.utc)
    session_row = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(raw_refresh),
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        user_agent=(request.headers.get("User-Agent") or "")[:255] or None,
        ip_address=_client_ip(request),
    )
    db.add(session_row)
    db.flush()

    if replaces_session is not None:
        replaces_session.revoked_at = now
        replaces_session.replaced_by_session_id = session_row.id

    access_token = create_access_token(
        user_id=user.id,
        platform_role=user.platform_role,
        settings=settings,
    )
    set_auth_cookies(
        response=response,
        access_token=access_token,
        refresh_token=raw_refresh,
        csrf_token=raw_csrf,
        settings=settings,
    )
    return session_row


def _create_one_time_token(
    *,
    db: Session,
    user: User,
    purpose: str,
    expires_delta: timedelta,
) -> str:
    # Invalidate older unused tokens of the same purpose
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
        )
        .values(used_at=datetime.now(timezone.utc))
    )
    raw_token = generate_opaque_token(32)
    db.add(
        AuthToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(timezone.utc) + expires_delta,
        )
    )
    return raw_token


def _build_me_response(db: Session, user: User) -> MeResponse:
    rows = db.scalars(
        select(BusinessMember)
        .options(joinedload(BusinessMember.business))
        .where(
            BusinessMember.user_id == user.id,
            BusinessMember.is_active.is_(True),
        )
        .order_by(BusinessMember.created_at.asc())
    ).all()
    memberships = [
        MembershipSummary(
            business_id=m.business_id,
            business_name=m.business.name,
            business_slug=m.business.slug,
            role=m.role,
            is_active=m.is_active,
        )
        for m in rows
    ]
    return MeResponse(
        user=UserResponse.model_validate(user),
        memberships=memberships,
        needs_onboarding=len(memberships) == 0 and user.platform_role != "super_admin",
    )


@router.post("/register", status_code=status.HTTP_201_CREATED, summary="Register a new user account")
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    enforce_auth_rate_limit(request, "register")

    existing = db.scalars(select(User).where(User.email == payload.email)).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "EMAIL_ALREADY_REGISTERED",
                "message": "An account with this email already exists.",
            },
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone.strip() if payload.phone else None,
        password_hash=hash_password(payload.password),
        preferred_language=payload.preferred_language,
        platform_role="user",
        email_verified=False,
        is_active=True,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    verify_token = _create_one_time_token(
        db=db,
        user=user,
        purpose="email_verification",
        expires_delta=timedelta(hours=settings.EMAIL_VERIFICATION_EXPIRE_HOURS),
    )
    _issue_session_cookies(db=db, user=user, request=request, response=response, settings=settings)
    record_audit_event(
        db,
        action="auth.register",
        entity_type="user",
        actor_user_id=user.id,
        entity_id=user.id,
        ip_address=_client_ip(request),
    )
    db.commit()
    db.refresh(user)

    send_verification_email(to_email=user.email, token=verify_token, settings=settings)
    return {"data": _build_me_response(db, user).model_dump(mode="json")}


@router.post("/login", summary="Sign in with email and password")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    enforce_auth_rate_limit(request, "login")

    user = db.scalars(select(User).where(User.email == payload.email)).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "Invalid email or password.",
            },
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ACCOUNT_DISABLED", "message": "This account has been disabled."},
        )

    user.last_login_at = datetime.now(timezone.utc)
    _issue_session_cookies(db=db, user=user, request=request, response=response, settings=settings)
    record_audit_event(
        db,
        action="auth.login",
        entity_type="user",
        actor_user_id=user.id,
        entity_id=user.id,
        ip_address=_client_ip(request),
    )
    db.commit()
    db.refresh(user)

    return {"data": _build_me_response(db, user).model_dump(mode="json")}


@router.post("/refresh", summary="Rotate refresh token and issue new access cookie")
def refresh_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    enforce_auth_rate_limit(request, "refresh")

    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if not raw_refresh:
        clear_auth_cookies(response, settings)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "REFRESH_MISSING", "message": "Session expired. Please sign in again."},
        )

    token_hash = hash_token(raw_refresh)
    session_row = db.scalars(
        select(UserSession).where(UserSession.refresh_token_hash == token_hash)
    ).first()

    if session_row is None:
        clear_auth_cookies(response, settings)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "REFRESH_INVALID", "message": "Invalid session token."},
        )

    # Replay detection: previously revoked/rotated token reused -> revoke all user sessions
    if session_row.revoked_at is not None:
        db.execute(
            update(UserSession)
            .where(UserSession.user_id == session_row.user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
        record_audit_event(
            db,
            action="auth.refresh_replay_detected",
            entity_type="user_session",
            actor_user_id=session_row.user_id,
            entity_id=session_row.id,
            ip_address=_client_ip(request),
        )
        db.commit()
        clear_auth_cookies(response, settings)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "REFRESH_REUSED",
                "message": "Session security alert. Please sign in again.",
            },
        )

    if _as_utc(session_row.expires_at) <= datetime.now(timezone.utc):
        session_row.revoked_at = datetime.now(timezone.utc)
        db.commit()
        clear_auth_cookies(response, settings)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "REFRESH_EXPIRED", "message": "Session expired. Please sign in again."},
        )

    user = db.get(User, session_row.user_id)
    if user is None or not user.is_active:
        session_row.revoked_at = datetime.now(timezone.utc)
        db.commit()
        clear_auth_cookies(response, settings)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "USER_INACTIVE", "message": "Account is unavailable."},
        )

    _issue_session_cookies(
        db=db,
        user=user,
        request=request,
        response=response,
        settings=settings,
        replaces_session=session_row,
    )
    db.commit()
    return {"data": {"refreshed": True}}


@router.post("/logout", summary="Revoke current session and clear authentication cookies")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if raw_refresh:
        session_row = db.scalars(
            select(UserSession).where(UserSession.refresh_token_hash == hash_token(raw_refresh))
        ).first()
        if session_row is not None and session_row.revoked_at is None:
            session_row.revoked_at = datetime.now(timezone.utc)
            record_audit_event(
                db,
                action="auth.logout",
                entity_type="user",
                actor_user_id=session_row.user_id,
                entity_id=session_row.user_id,
                ip_address=_client_ip(request),
            )
            db.commit()

    clear_auth_cookies(response, settings)
    return {"data": {"logged_out": True}}


@router.get("/me", summary="Get authenticated user and business memberships")
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return {"data": _build_me_response(db, current_user).model_dump(mode="json")}


@router.patch("/language", summary="Update authenticated user's preferred UI language")
def update_language(
    payload: UpdateLanguageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    current_user.preferred_language = payload.preferred_language
    db.commit()
    db.refresh(current_user)
    return {"data": {"preferred_language": current_user.preferred_language}}


@router.post("/verify-email", summary="Verify email address using a one-time token")
def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    enforce_auth_rate_limit(request, "verify_email")
    token_row = db.scalars(
        select(AuthToken).where(
            AuthToken.token_hash == hash_token(payload.token),
            AuthToken.purpose == "email_verification",
            AuthToken.used_at.is_(None),
        )
    ).first()
    if token_row is None or _as_utc(token_row.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_OR_EXPIRED_TOKEN", "message": "Verification link is invalid or expired."},
        )

    user = db.get(User, token_row.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "Account not found."},
        )
    user.email_verified = True
    token_row.used_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        action="auth.email_verified",
        entity_type="user",
        actor_user_id=user.id,
        entity_id=user.id,
        ip_address=_client_ip(request),
    )
    db.commit()
    return {"data": {"email_verified": True}}


@router.post("/forgot-password", summary="Request a password reset email")
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    enforce_auth_rate_limit(request, "forgot_password")

    user = db.scalars(select(User).where(User.email == payload.email)).first()
    if user is not None and user.is_active:
        reset_token = _create_one_time_token(
            db=db,
            user=user,
            purpose="password_reset",
            expires_delta=timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES),
        )
        record_audit_event(
            db,
            action="auth.password_reset_requested",
            entity_type="user",
            actor_user_id=user.id,
            entity_id=user.id,
            ip_address=_client_ip(request),
        )
        db.commit()
        send_password_reset_email(to_email=user.email, token=reset_token, settings=settings)

    # Neutral response prevents email enumeration
    return {
        "data": {
            "message": "If an account exists for this email, password reset instructions have been queued."
        }
    }


@router.post("/reset-password", summary="Reset password using a one-time reset token")
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    enforce_auth_rate_limit(request, "reset_password")

    token_row = db.scalars(
        select(AuthToken).where(
            AuthToken.token_hash == hash_token(payload.token),
            AuthToken.purpose == "password_reset",
            AuthToken.used_at.is_(None),
        )
    ).first()
    if token_row is None or _as_utc(token_row.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_OR_EXPIRED_TOKEN", "message": "Password reset link is invalid or expired."},
        )

    user = db.get(User, token_row.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "Account not found."},
        )

    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.new_password)
    token_row.used_at = now
    # Revoke all existing sessions after password change
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    record_audit_event(
        db,
        action="auth.password_reset_completed",
        entity_type="user",
        actor_user_id=user.id,
        entity_id=user.id,
        ip_address=_client_ip(request),
    )
    db.commit()
    clear_auth_cookies(response, settings)
    return {"data": {"password_reset": True}}
