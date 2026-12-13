import math
import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission
from backend.app.database import get_db
from backend.app.dependencies import require_permission
from backend.app.models.user import User
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.course import CourseCreate, CourseGraphResponse, CourseOut, CourseUpdate
from backend.app.services.audit_service import extract_client_ip
from backend.app.services.course_service import (
    create_course,
    get_course_graph_analysis,
    list_courses,
    update_course,
)

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get("", response_model=PaginatedResponse[CourseOut])
async def get_courses(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    department_id: uuid.UUID | None = Query(None),
    semester: int | None = Query(None, ge=1, le=8),
    search: str | None = Query(None, max_length=120),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.COURSES_READ)),
) -> PaginatedResponse[CourseOut]:
    rows, total = await list_courses(
        db,
        page=page,
        page_size=page_size,
        department_id=department_id,
        semester=semester,
        search=search,
    )
    return PaginatedResponse(
        items=[CourseOut.model_validate(c) for c in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/prerequisite-graph", response_model=CourseGraphResponse)
async def get_prerequisite_graph(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.COURSES_READ)),
) -> CourseGraphResponse:
    """Return course prerequisite DAG and topological ordering computed via AdjacencyListGraph."""
    return await get_course_graph_analysis(db)


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
async def post_course(
    payload: CourseCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.COURSES_MANAGE)),
) -> CourseOut:
    course = await create_course(
        db,
        payload=payload,
        actor_id=current_user.id,
        ip_address=extract_client_ip(request),
    )
    return CourseOut.model_validate(course)


@router.patch("/{course_id}", response_model=CourseOut)
async def patch_course(
    course_id: uuid.UUID,
    payload: CourseUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.COURSES_MANAGE)),
) -> CourseOut:
    course = await update_course(
        db,
        course_id=course_id,
        payload=payload,
        actor_id=current_user.id,
        ip_address=extract_client_ip(request),
    )
    return CourseOut.model_validate(course)
