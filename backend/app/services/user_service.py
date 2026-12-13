import uuid

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.security import hash_password
from backend.app.exceptions import AppException
from backend.app.models.department import Department
from backend.app.models.user import Role, User
from backend.app.schemas.department import DepartmentOut
from backend.app.schemas.user import UserCreate, UserOut, UserUpdate
from backend.app.services.audit_service import record_audit_log


def serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role_name=user.role.name,
        is_active=user.is_active,
        failed_login_attempts=user.failed_login_attempts,
        locked_until=user.locked_until,
        last_login_at=user.last_login_at,
        departments=[DepartmentOut.model_validate(d) for d in user.departments],
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


async def list_users(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    role_name: str | None = None,
) -> tuple[list[User], int]:
    stmt = select(User)
    count_stmt = select(func.count(User.id))

    if search:
        pattern = f"%{search.strip()}%"
        cond = User.full_name.ilike(pattern) | User.email.ilike(pattern)
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    if role_name:
        stmt = stmt.join(Role).where(Role.name == role_name)
        count_stmt = count_stmt.join(Role).where(Role.name == role_name)

    total = (await db.execute(count_stmt)).scalar_one()
    users = (
        await db.execute(
            stmt.order_by(User.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return list(users), int(total)


async def create_user(
    db: AsyncSession,
    *,
    payload: UserCreate,
    actor_id: uuid.UUID,
    ip_address: str | None,
) -> User:
    normalized_email = payload.email.strip().lower()
    existing = (
        await db.execute(select(User).where(User.email == normalized_email))
    ).scalar_one_or_none()
    if existing is not None:
        raise AppException(
            status_code=status.HTTP_409_CONFLICT,
            code="EMAIL_EXISTS",
            message="A user with this email already exists.",
        )

    role = (await db.execute(select(Role).where(Role.name == payload.role_name))).scalar_one_or_none()
    if role is None:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_ROLE",
            message=f"Role '{payload.role_name}' does not exist.",
        )

    departments: list[Department] = []
    if payload.department_ids:
        departments = list(
            (
                await db.execute(
                    select(Department).where(Department.id.in_(payload.department_ids))
                )
            )
            .scalars()
            .all()
        )
        if len(departments) != len(set(payload.department_ids)):
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="INVALID_DEPARTMENTS",
                message="One or more department IDs do not exist.",
            )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=payload.is_active,
        departments=departments,
    )
    db.add(user)
    await db.flush()
    await record_audit_log(
        db,
        user_id=actor_id,
        action="CREATE",
        entity="user",
        entity_id=user.id,
        details={"email": user.email, "role": role.name},
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(user)
    return user


async def update_user(
    db: AsyncSession,
    *,
    target_user_id: uuid.UUID,
    payload: UserUpdate,
    actor_id: uuid.UUID,
    ip_address: str | None,
) -> User:
    user = (await db.execute(select(User).where(User.id == target_user_id))).scalar_one_or_none()
    if user is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="USER_NOT_FOUND",
            message="User not found.",
        )

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()

    if payload.role_name is not None:
        role = (
            await db.execute(select(Role).where(Role.name == payload.role_name))
        ).scalar_one_or_none()
        if role is None:
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="INVALID_ROLE",
                message=f"Role '{payload.role_name}' does not exist.",
            )
        user.role_id = role.id

    if payload.department_ids is not None:
        departments = list(
            (
                await db.execute(
                    select(Department).where(Department.id.in_(payload.department_ids))
                )
            )
            .scalars()
            .all()
        )
        if len(departments) != len(set(payload.department_ids)):
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="INVALID_DEPARTMENTS",
                message="One or more department IDs do not exist.",
            )
        user.departments = departments

    if payload.is_active is not None:
        if user.id == actor_id and not payload.is_active:
            raise AppException(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="SELF_DEACTIVATE_FORBIDDEN",
                message="You cannot deactivate your own Super Admin account.",
            )
        user.is_active = payload.is_active

    if payload.unlock_account:
        user.failed_login_attempts = 0
        user.locked_until = None

    await record_audit_log(
        db,
        user_id=actor_id,
        action="UPDATE",
        entity="user",
        entity_id=user.id,
        details=payload.model_dump(exclude_none=True, mode="json"),
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(user)
    return user
