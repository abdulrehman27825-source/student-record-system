from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.schemas.auth import (
    AuthenticatedUserOut,
    AuthSessionResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    ResetPasswordRequest,
)
from backend.app.schemas.common import MessageResponse
from backend.app.services.audit_service import extract_client_ip, record_audit_log
from backend.app.services.auth_service import (
    REFRESH_COOKIE_NAME,
    authenticate_user,
    change_own_password,
    clear_auth_cookies,
    refresh_user_session,
    request_password_reset,
    reset_password_with_token,
    serialize_auth_user,
    set_auth_cookies,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=AuthSessionResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthSessionResponse:
    """Authenticate credentials and issue httpOnly JWT access + refresh cookies."""
    user, access, refresh = await authenticate_user(
        db,
        email=payload.email,
        password=payload.password,
        ip_address=extract_client_ip(request),
    )
    set_auth_cookies(response, access, refresh)
    return AuthSessionResponse(user=serialize_auth_user(user), message="Signed in successfully.")


@router.post("/refresh", response_model=AuthSessionResponse)
async def refresh(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthSessionResponse:
    """Rotate refresh cookie and issue a fresh access token cookie."""
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    user, access, new_refresh = await refresh_user_session(db, refresh_token)
    set_auth_cookies(response, access, new_refresh)
    return AuthSessionResponse(user=serialize_auth_user(user), message="Session refreshed.")


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    """Clear auth cookies and record logout event."""
    clear_auth_cookies(response)
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="LOGOUT",
        entity="auth",
        entity_id=current_user.id,
        ip_address=extract_client_ip(request),
        commit=True,
    )
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=AuthenticatedUserOut)
async def me(current_user: User = Depends(get_current_user)) -> AuthenticatedUserOut:
    """Return the currently authenticated user's profile, role, and permissions."""
    return serialize_auth_user(current_user)


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Send a single-use password reset link if the account exists."""
    await request_password_reset(
        db,
        email=payload.email,
        ip_address=extract_client_ip(request),
    )
    return MessageResponse(
        message="If an account matches that email, a password reset link has been sent."
    )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Consume a single-use password reset token and set a new password."""
    await reset_password_with_token(
        db,
        raw_token=payload.token,
        new_password=payload.new_password,
        ip_address=extract_client_ip(request),
    )
    return MessageResponse(message="Password has been reset successfully. You may now sign in.")


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    """Allow an authenticated user to change their own password."""
    await change_own_password(
        db,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
        ip_address=extract_client_ip(request),
    )
    return MessageResponse(message="Password updated successfully.")
