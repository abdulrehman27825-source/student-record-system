from datetime import datetime, timedelta, timezone
import uuid

from fastapi import Response, status
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import get_settings
from backend.app.core.permissions import ROLE_PERMISSIONS
from backend.app.core.rate_limit import enforce_rate_limit, reset_rate_limit
from backend.app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    generate_reset_token,
    hash_password,
    hash_token,
    verify_password,
)
from backend.app.exceptions import AppException
from backend.app.models.password_reset import PasswordResetToken
from backend.app.models.user import User
from backend.app.schemas.auth import AuthenticatedUserOut
from backend.app.schemas.department import DepartmentOut
from backend.app.services.audit_service import record_audit_log
from backend.app.services.email_service import send_password_reset_email

ACCESS_COOKIE_NAME = "srms_access_token"
REFRESH_COOKIE_NAME = "srms_refresh_token"


def serialize_auth_user(user: User) -> AuthenticatedUserOut:
    role_name = user.role.name
    perms = sorted(p.value for p in ROLE_PERMISSIONS.get(role_name, set()))
    return AuthenticatedUserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role_name,
        is_active=user.is_active,
        permissions=perms,
        departments=[DepartmentOut.model_validate(d) for d in user.departments],
        last_login_at=user.last_login_at,
    )


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    settings = get_settings()
    common_kwargs = {
        "httponly": True,
        "secure": settings.cookie_secure,
        "samesite": settings.cookie_samesite,
        "path": "/",
    }
    if settings.cookie_domain:
        common_kwargs["domain"] = settings.cookie_domain

    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        max_age=settings.access_token_expire_minutes * 60,
        **common_kwargs,
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.refresh_token_expire_days * 86400,
        **common_kwargs,
    )


def clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    kwargs = {"path": "/"}
    if settings.cookie_domain:
        kwargs["domain"] = settings.cookie_domain
    response.delete_cookie(ACCESS_COOKIE_NAME, **kwargs)
    response.delete_cookie(REFRESH_COOKIE_NAME, **kwargs)


async def authenticate_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    ip_address: str | None,
) -> tuple[User, str, str]:
    settings = get_settings()
    normalized_email = email.strip().lower()
    rate_key = f"login:{ip_address or 'unknown'}:{normalized_email}"
    await enforce_rate_limit(db, rate_key)

    user = (
        await db.execute(select(User).where(User.email == normalized_email))
    ).scalar_one_or_none()

    now = datetime.now(timezone.utc)
    if user is None:
        await record_audit_log(
            db,
            action="LOGIN_FAILED",
            entity="auth",
            details={"email": normalized_email, "reason": "unknown_user"},
            ip_address=ip_address,
            commit=True,
        )
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
        )

    if not user.is_active:
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="ACCOUNT_DISABLED",
            message="This account has been deactivated. Contact an administrator.",
        )

    if user.locked_until is not None:
        locked_until = (
            user.locked_until.replace(tzinfo=timezone.utc)
            if user.locked_until.tzinfo is None
            else user.locked_until
        )
        if locked_until > now:
            remaining = int((locked_until - now).total_seconds() // 60) + 1
            raise AppException(
                status_code=status.HTTP_423_LOCKED,
                code="ACCOUNT_LOCKED",
                message=f"Account temporarily locked due to failed logins. Try again in {remaining} minute(s).",
            )
        user.locked_until = None
        user.failed_login_attempts = 0

    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.max_failed_login_attempts:
            user.locked_until = now + timedelta(minutes=settings.account_lockout_minutes)
        await record_audit_log(
            db,
            user_id=user.id,
            action="LOGIN_FAILED",
            entity="auth",
            entity_id=user.id,
            details={
                "failed_attempts": user.failed_login_attempts,
                "locked": user.locked_until is not None,
            },
            ip_address=ip_address,
        )
        await db.commit()
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
        )

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    await record_audit_log(
        db,
        user_id=user.id,
        action="LOGIN",
        entity="auth",
        entity_id=user.id,
        details={"role": user.role.name},
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(user)
    await reset_rate_limit(db, rate_key)

    access = create_access_token(str(user.id), user.role.name)
    refresh = create_refresh_token(str(user.id))
    return user, access, refresh


async def refresh_user_session(db: AsyncSession, refresh_token: str | None) -> tuple[User, str, str]:
    if not refresh_token:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="MISSING_REFRESH_TOKEN",
            message="Refresh token not found.",
        )
    try:
        payload = decode_refresh_token(refresh_token)
        user_id = uuid.UUID(str(payload["sub"]))
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_REFRESH_TOKEN",
            message="Invalid or expired refresh token.",
        ) from exc

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_SESSION",
            message="User account is unavailable.",
        )

    access = create_access_token(str(user.id), user.role.name)
    new_refresh = create_refresh_token(str(user.id))
    return user, access, new_refresh


async def request_password_reset(
    db: AsyncSession,
    *,
    email: str,
    ip_address: str | None,
) -> None:
    settings = get_settings()
    normalized = email.strip().lower()
    await enforce_rate_limit(db, f"pwd_reset:{ip_address or 'unknown'}", max_attempts=5, window_seconds=300)

    user = (await db.execute(select(User).where(User.email == normalized))).scalar_one_or_none()
    if user is None or not user.is_active:
        return

    raw_token, token_digest = generate_reset_token()
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.password_reset_expire_minutes
    )
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=token_digest,
            expires_at=expires_at,
        )
    )
    await record_audit_log(
        db,
        user_id=user.id,
        action="PASSWORD_RESET_REQUEST",
        entity="user",
        entity_id=user.id,
        ip_address=ip_address,
    )
    await db.commit()

    reset_url = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw_token}"
    await send_password_reset_email(user.email, user.full_name, reset_url)


async def reset_password_with_token(
    db: AsyncSession,
    *,
    raw_token: str,
    new_password: str,
    ip_address: str | None,
) -> None:
    token_digest = hash_token(raw_token)
    now = datetime.now(timezone.utc)

    record = (
        await db.execute(
            select(PasswordResetToken).where(PasswordResetToken.token_hash == token_digest)
        )
    ).scalar_one_or_none()

    if record is None or record.used_at is not None:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_RESET_TOKEN",
            message="Password reset token is invalid or has already been used.",
        )

    expires_at = (
        record.expires_at.replace(tzinfo=timezone.utc)
        if record.expires_at.tzinfo is None
        else record.expires_at
    )
    if expires_at <= now:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="EXPIRED_RESET_TOKEN",
            message="Password reset token has expired.",
        )

    user = (await db.execute(select(User).where(User.id == record.user_id))).scalar_one_or_none()
    if user is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="USER_NOT_FOUND",
            message="Associated user account no longer exists.",
        )

    user.password_hash = hash_password(new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    record.used_at = now
    await record_audit_log(
        db,
        user_id=user.id,
        action="PASSWORD_RESET_COMPLETE",
        entity="user",
        entity_id=user.id,
        ip_address=ip_address,
    )
    await db.commit()


async def change_own_password(
    db: AsyncSession,
    *,
    user: User,
    current_password: str,
    new_password: str,
    ip_address: str | None,
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="WRONG_PASSWORD",
            message="Current password is incorrect.",
        )
    user.password_hash = hash_password(new_password)
    await record_audit_log(
        db,
        user_id=user.id,
        action="PASSWORD_CHANGE",
        entity="user",
        entity_id=user.id,
        ip_address=ip_address,
    )
    await db.commit()
