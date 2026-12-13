import math
import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission
from backend.app.database import get_db
from backend.app.dependencies import require_permission
from backend.app.models.user import User
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.enrollment import (
    EnrollmentCreate,
    EnrollmentOut,
    MarkUpsert,
    StudentTranscriptOut,
)
from backend.app.services.audit_service import extract_client_ip
from backend.app.services.enrollment_service import (
    enroll_student,
    get_student_transcript,
    list_enrollments,
    serialize_enrollment,
    upsert_enrollment_marks,
)

router = APIRouter(prefix="/enrollments", tags=["Enrollments & Marks"])


@router.get("", response_model=PaginatedResponse[EnrollmentOut])
async def get_enrollments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    student_id: uuid.UUID | None = Query(None),
    course_id: uuid.UUID | None = Query(None),
    department_id: uuid.UUID | None = Query(None),
    academic_term: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.ENROLLMENTS_READ)),
) -> PaginatedResponse[EnrollmentOut]:
    rows, total = await list_enrollments(
        db,
        current_user=current_user,
        page=page,
        page_size=page_size,
        student_id=student_id,
        course_id=course_id,
        department_id=department_id,
        academic_term=academic_term,
    )
    return PaginatedResponse(
        items=[serialize_enrollment(enr, stu) for enr, stu in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.post("", response_model=EnrollmentOut, status_code=status.HTTP_201_CREATED)
async def post_enrollment(
    payload: EnrollmentCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.ENROLLMENTS_WRITE)),
) -> EnrollmentOut:
    enr, stu = await enroll_student(
        db,
        payload=payload,
        current_user=current_user,
        ip_address=extract_client_ip(request),
    )
    return serialize_enrollment(enr, stu)


@router.put("/{enrollment_id}/marks", response_model=EnrollmentOut)
async def put_marks(
    enrollment_id: uuid.UUID,
    payload: MarkUpsert,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.MARKS_WRITE)),
) -> EnrollmentOut:
    enr, stu = await upsert_enrollment_marks(
        db,
        enrollment_id=enrollment_id,
        payload=payload,
        current_user=current_user,
        ip_address=extract_client_ip(request),
    )
    return serialize_enrollment(enr, stu)


@router.get("/transcript/{student_id}", response_model=StudentTranscriptOut)
async def get_transcript(
    student_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.ENROLLMENTS_READ)),
) -> StudentTranscriptOut:
    return await get_student_transcript(db, student_id=student_id, current_user=current_user)
