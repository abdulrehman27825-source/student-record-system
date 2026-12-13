import uuid

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission
from backend.app.database import get_db
from backend.app.dependencies import require_permission
from backend.app.models.enrollment import Enrollment
from backend.app.models.queue_undo import ImportJob
from backend.app.models.user import User
from backend.app.schemas.student import (
    ImportJobOut,
    StudentCreate,
    StudentCsvImportReport,
    StudentDsaQueryResponse,
    StudentLookupResponse,
    StudentOut,
    StudentUpdate,
)
from backend.app.services.audit_service import extract_client_ip, record_audit_log
from backend.app.services.pdf_service import generate_student_profile_pdf
from backend.app.services.storage_service import upload_student_avatar
from backend.app.services.student_service import (
    create_student,
    enqueue_import_job,
    export_students_csv,
    get_student_by_id,
    import_students_csv,
    list_students_with_dsa,
    lookup_student_dsa,
    process_import_queue_fifo,
    restore_student,
    soft_delete_student,
    undo_last_student_action,
    update_student,
)
from dsa.sorting import SortAlgorithmName

router = APIRouter(prefix="/students", tags=["Students"])


@router.get("", response_model=StudentDsaQueryResponse)
async def get_students(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None, max_length=120),
    department_id: uuid.UUID | None = Query(None),
    semester: int | None = Query(None, ge=1, le=8),
    status_filter: str | None = Query(None, alias="status"),
    include_deleted: bool = Query(False),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    dsa_sort: SortAlgorithmName | None = Query(None),
    min_cgpa: float | None = Query(None, ge=0.0, le=4.0),
    max_cgpa: float | None = Query(None, ge=0.0, le=4.0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_READ)),
) -> StudentDsaQueryResponse:
    return await list_students_with_dsa(
        db,
        current_user=current_user,
        page=page,
        page_size=page_size,
        search=search,
        department_id=department_id,
        semester=semester,
        student_status=status_filter,
        include_deleted=include_deleted,
        sort_by=sort_by,
        sort_order=sort_order,
        dsa_sort=dsa_sort,
        min_cgpa=min_cgpa,
        max_cgpa=max_cgpa,
    )


@router.get("/lookup", response_model=StudentLookupResponse)
async def lookup_student(
    q: str = Query(..., min_length=1, max_length=120),
    method: str = Query("hash", pattern="^(hash|linear|binary_iterative|binary_recursive)$"),
    field: str = Query("student_code", pattern="^(student_code|registration_number|full_name)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_READ)),
) -> StudentLookupResponse:
    """Lookup student using custom HashTable, BinarySearch, or LinearSearch."""
    return await lookup_student_dsa(
        db,
        current_user=current_user,
        query_value=q,
        method=method,
        field=field,
    )


@router.post("/undo", response_model=StudentOut)
async def undo_student_change(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_RESTORE)),
) -> StudentOut:
    """Undo the last student edit or soft-delete using our manual Stack."""
    student = await undo_last_student_action(
        db,
        current_user=current_user,
        ip_address=extract_client_ip(request),
    )
    return StudentOut.model_validate(student)


@router.get("/export/csv")
async def export_csv(
    department_id: uuid.UUID | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_EXPORT)),
) -> Response:
    csv_text = await export_students_csv(
        db,
        current_user=current_user,
        department_id=department_id,
        student_status=status_filter,
    )
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="srms_students.csv"'},
    )


@router.post("/import/csv", response_model=StudentCsvImportReport)
async def import_csv(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_IMPORT)),
) -> StudentCsvImportReport:
    raw = await file.read()
    csv_text = raw.decode("utf-8-sig", errors="replace")
    return await import_students_csv(
        db,
        csv_text=csv_text,
        current_user=current_user,
        ip_address=extract_client_ip(request),
    )


@router.get("/import-queue", response_model=list[ImportJobOut])
async def list_import_queue(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.STUDENTS_IMPORT)),
) -> list[ImportJobOut]:
    jobs = (
        await db.execute(select(ImportJob).order_by(ImportJob.created_at.desc()).limit(25))
    ).scalars().all()
    return [ImportJobOut.model_validate(j) for j in jobs]


@router.post("/import-queue", response_model=ImportJobOut, status_code=status.HTTP_202_ACCEPTED)
async def enqueue_csv_import(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_IMPORT)),
) -> ImportJobOut:
    raw = await file.read()
    csv_text = raw.decode("utf-8-sig", errors="replace")
    job = await enqueue_import_job(db, csv_text=csv_text, current_user=current_user)
    return ImportJobOut.model_validate(job)


@router.post("/import-queue/process", response_model=list[ImportJobOut])
async def process_import_queue(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_IMPORT)),
) -> list[ImportJobOut]:
    """Process all pending import jobs in strict FIFO Queue order."""
    jobs = await process_import_queue_fifo(
        db, current_user=current_user, ip_address=extract_client_ip(request)
    )
    return [ImportJobOut.model_validate(j) for j in jobs]


@router.post("", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
async def post_student(
    payload: StudentCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_CREATE)),
) -> StudentOut:
    student = await create_student(
        db,
        payload=payload,
        current_user=current_user,
        ip_address=extract_client_ip(request),
    )
    return StudentOut.model_validate(student)


@router.get("/{student_id}", response_model=StudentOut)
async def get_student(
    student_id: uuid.UUID,
    include_deleted: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_READ)),
) -> StudentOut:
    student = await get_student_by_id(
        db, student_id=student_id, current_user=current_user, include_deleted=include_deleted
    )
    return StudentOut.model_validate(student)


@router.patch("/{student_id}", response_model=StudentOut)
async def patch_student(
    student_id: uuid.UUID,
    payload: StudentUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_UPDATE)),
) -> StudentOut:
    student = await update_student(
        db,
        student_id=student_id,
        payload=payload,
        current_user=current_user,
        ip_address=extract_client_ip(request),
    )
    return StudentOut.model_validate(student)


@router.delete("/{student_id}", response_model=StudentOut)
async def delete_student(
    student_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_DELETE)),
) -> StudentOut:
    student = await soft_delete_student(
        db,
        student_id=student_id,
        current_user=current_user,
        ip_address=extract_client_ip(request),
    )
    return StudentOut.model_validate(student)


@router.post("/{student_id}/restore", response_model=StudentOut)
async def post_restore_student(
    student_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_RESTORE)),
) -> StudentOut:
    student = await restore_student(
        db,
        student_id=student_id,
        current_user=current_user,
        ip_address=extract_client_ip(request),
    )
    return StudentOut.model_validate(student)


@router.post("/{student_id}/avatar", response_model=StudentOut)
async def upload_avatar(
    student_id: uuid.UUID,
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_UPDATE)),
) -> StudentOut:
    student = await get_student_by_id(db, student_id=student_id, current_user=current_user)
    image_url = await upload_student_avatar(student.id, file)
    student.profile_image_url = image_url
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="UPDATE",
        entity="student_avatar",
        entity_id=student.id,
        details={"profile_image_url": image_url},
        ip_address=extract_client_ip(request),
    )
    await db.commit()
    await db.refresh(student)
    return StudentOut.model_validate(student)


@router.get("/{student_id}/pdf")
async def export_student_pdf(
    student_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.STUDENTS_READ)),
) -> Response:
    student = await get_student_by_id(db, student_id=student_id, current_user=current_user)
    enrollments = list(
        (
            await db.execute(
                select(Enrollment)
                .where(Enrollment.student_id == student.id)
                .order_by(Enrollment.semester.asc())
            )
        )
        .scalars()
        .all()
    )
    pdf_bytes = generate_student_profile_pdf(student, enrollments)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{student.student_code}_profile.pdf"'
        },
    )
