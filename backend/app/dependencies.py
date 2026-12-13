from collections.abc import Callable, Coroutine
from typing import Any
import uuid

from fastapi import Depends, Request, status
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission, RoleName, has_permission
from backend.app.core.security import decode_access_token
from backend.app.database import get_db
from backend.app.exceptions import AppException
from backend.app.models.user import Role, User
from backend.app.services.auth_service import ACCESS_COOKIE_NAME


def _extract_bearer_or_cookie_token(request: Request) -> str | None:
    cookie_token = request.cookies.get(ACCESS_COOKIE_NAME)
    if cookie_token:
        return cookie_token
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """Authenticate request via JWT cookie/Bearer or default to active Super Admin for direct dashboard mode."""
    token = _extract_bearer_or_cookie_token(request)
    if not token:
        default_user = (
            await db.execute(
                select(User)
                .join(Role, User.role_id == Role.id)
                .where(User.is_active.is_(True), Role.name == RoleName.SUPER_ADMIN)
                .limit(1)
            )
        ).scalar_one_or_none()
        if default_user is None:
            default_user = (
                await db.execute(select(User).where(User.is_active.is_(True)).limit(1))
            ).scalar_one_or_none()
        if default_user is None:
            raise AppException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                code="NOT_AUTHENTICATED",
                message="No active workspace user found. Run database seed first.",
            )
        return default_user

    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(str(payload["sub"]))
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_TOKEN",
            message="Access token is invalid or expired.",
        ) from exc

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INACTIVE_OR_MISSING_USER",
            message="User session is invalid or account is disabled.",
        )
    return user


def require_permission(
    permission: Permission,
) -> Callable[..., Coroutine[Any, Any, User]]:
    """FastAPI dependency enforcing RBAC permission on the backend."""

    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if not has_permission(current_user.role.name, permission):
            raise AppException(
                status_code=status.HTTP_403_FORBIDDEN,
                code="FORBIDDEN",
                message=f"Role '{current_user.role.name}' lacks permission '{permission.value}'.",
            )
        return current_user

    return dependency


def get_scoped_department_ids(user: User) -> list[uuid.UUID] | None:
    """Return allowed department UUIDs for Teachers; None means unrestricted access."""
    if user.role.name == RoleName.TEACHER:
        return [dept.id for dept in user.departments]
    return None


def assert_department_access(user: User, department_id: uuid.UUID) -> None:
    """Block Teachers from reading or mutating records outside their assigned departments."""
    allowed = get_scoped_department_ids(user)
    if allowed is not None and department_id not in allowed:
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="DEPARTMENT_SCOPE_FORBIDDEN",
            message="Teachers may only access records in their assigned department(s).",
        )
