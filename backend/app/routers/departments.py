import uuid

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission
from backend.app.database import get_db
from backend.app.dependencies import get_current_user, require_permission
from backend.app.exceptions import AppException
from backend.app.models.department import Department
from backend.app.models.user import User
from backend.app.schemas.department import DepartmentCreate, DepartmentOut, DepartmentUpdate
from backend.app.services.audit_service import extract_client_ip, record_audit_log

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("", response_model=list[DepartmentOut])
async def list_departments(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[DepartmentOut]:
    depts = (await db.execute(select(Department).order_by(Department.code))).scalars().all()
    return [DepartmentOut.model_validate(d) for d in depts]


@router.post("", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
async def create_department(
    payload: DepartmentCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DEPARTMENTS_MANAGE)),
) -> DepartmentOut:
    code = payload.code.strip().upper()
    existing = (
        await db.execute(
            select(Department).where(
                (Department.code == code) | (Department.name == payload.name.strip())
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise AppException(
            status_code=status.HTTP_409_CONFLICT,
            code="DEPARTMENT_EXISTS",
            message="A department with this code or name already exists.",
        )

    dept = Department(
        code=code,
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
    )
    db.add(dept)
    await db.flush()
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="CREATE",
        entity="department",
        entity_id=dept.id,
        details={"code": dept.code, "name": dept.name},
        ip_address=extract_client_ip(request),
    )
    await db.commit()
    await db.refresh(dept)
    return DepartmentOut.model_validate(dept)


@router.patch("/{department_id}", response_model=DepartmentOut)
async def update_department(
    department_id: uuid.UUID,
    payload: DepartmentUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DEPARTMENTS_MANAGE)),
) -> DepartmentOut:
    dept = (
        await db.execute(select(Department).where(Department.id == department_id))
    ).scalar_one_or_none()
    if dept is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="DEPARTMENT_NOT_FOUND",
            message="Department not found.",
        )

    if payload.code is not None:
        dept.code = payload.code.strip().upper()
    if payload.name is not None:
        dept.name = payload.name.strip()
    if payload.description is not None:
        dept.description = payload.description.strip()

    await record_audit_log(
        db,
        user_id=current_user.id,
        action="UPDATE",
        entity="department",
        entity_id=dept.id,
        details=payload.model_dump(exclude_none=True),
        ip_address=extract_client_ip(request),
    )
    await db.commit()
    await db.refresh(dept)
    return DepartmentOut.model_validate(dept)
