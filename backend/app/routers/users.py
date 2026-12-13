import math
import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission
from backend.app.database import get_db
from backend.app.dependencies import require_permission
from backend.app.models.user import Role, User
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.user import RoleOut, UserCreate, UserOut, UserUpdate
from backend.app.services.audit_service import extract_client_ip
from backend.app.services.user_service import (
    create_user,
    list_users,
    serialize_user,
    update_user,
)

router = APIRouter(prefix="/users", tags=["Users & Roles"])


@router.get("/roles", response_model=list[RoleOut])
async def get_roles(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.USERS_MANAGE)),
) -> list[RoleOut]:
    roles = (await db.execute(select(Role).order_by(Role.name))).scalars().all()
    return [RoleOut.model_validate(r) for r in roles]


@router.get("", response_model=PaginatedResponse[UserOut])
async def get_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None, max_length=120),
    role: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.USERS_MANAGE)),
) -> PaginatedResponse[UserOut]:
    items, total = await list_users(db, page=page, page_size=page_size, search=search, role_name=role)
    return PaginatedResponse(
        items=[serialize_user(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def post_user(
    payload: UserCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.USERS_MANAGE)),
) -> UserOut:
    user = await create_user(
        db,
        payload=payload,
        actor_id=current_user.id,
        ip_address=extract_client_ip(request),
    )
    return serialize_user(user)


@router.patch("/{user_id}", response_model=UserOut)
async def patch_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.USERS_MANAGE)),
) -> UserOut:
    user = await update_user(
        db,
        target_user_id=user_id,
        payload=payload,
        actor_id=current_user.id,
        ip_address=extract_client_ip(request),
    )
    return serialize_user(user)
