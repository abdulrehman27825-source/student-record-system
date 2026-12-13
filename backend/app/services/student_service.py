import csv
from datetime import date, datetime, timezone
import io
import math
from typing import Any
import uuid

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.dependencies import assert_department_access, get_scoped_department_ids
from backend.app.exceptions import AppException
from backend.app.models.department import Department
from backend.app.models.queue_undo import ImportJob, UndoAction
from backend.app.models.student import Student
from backend.app.models.user import User
from backend.app.schemas.student import (
    CsvRowError,
    DsaMetricsOut,
    StudentCreate,
    StudentCsvImportReport,
    StudentDsaQueryResponse,
    StudentLookupResponse,
    StudentOut,
    StudentUpdate,
)
from backend.app.services.audit_service import record_audit_log
from dsa.bst import BinarySearchTree
from dsa.hash_table import HashTable
from dsa.queue import LinkedQueue
from dsa.searching import (
    binary_search_iterative,
    binary_search_recursive,
    linear_search,
)
from dsa.sorting import SortAlgorithmName, make_student_key_fn, merge_sort, run_sort_algorithm
from dsa.stack import ArrayStack


def _metrics_to_out(m: Any) -> DsaMetricsOut:
    return DsaMetricsOut(
        algorithm=m.algorithm,
        comparisons=m.comparisons,
        swaps=m.swaps,
        steps=m.steps,
        execution_time_ms=m.execution_time_ms,
        input_size=m.input_size,
    )


def _student_snapshot(student: Student) -> dict[str, Any]:
    return {
        "student_code": student.student_code,
        "registration_number": student.registration_number,
        "full_name": student.full_name,
        "father_name": student.father_name,
        "email": student.email,
        "phone": student.phone,
        "department_id": str(student.department_id),
        "semester": student.semester,
        "section": student.section,
        "date_of_birth": student.date_of_birth.isoformat(),
        "gender": student.gender,
        "address": student.address,
        "enrollment_date": student.enrollment_date.isoformat(),
        "status": student.status,
        "is_deleted": student.is_deleted,
    }


def _apply_student_filters(
    stmt: Any,
    *,
    current_user: User,
    search: str | None = None,
    department_id: uuid.UUID | None = None,
    semester: int | None = None,
    student_status: str | None = None,
    include_deleted: bool = False,
) -> tuple[Any, bool]:
    scoped_depts = get_scoped_department_ids(current_user)
    if scoped_depts is not None:
        if not scoped_depts:
            return stmt, False
        stmt = stmt.where(Student.department_id.in_(scoped_depts))

    if not include_deleted:
        stmt = stmt.where(Student.is_deleted.is_(False))

    if department_id is not None:
        stmt = stmt.where(Student.department_id == department_id)
    if semester is not None:
        stmt = stmt.where(Student.semester == semester)
    if student_status:
        stmt = stmt.where(Student.status == student_status)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            Student.full_name.ilike(pattern)
            | Student.student_code.ilike(pattern)
            | Student.registration_number.ilike(pattern)
            | Student.email.ilike(pattern)
        )
    return stmt, True


async def list_students_with_dsa(
    db: AsyncSession,
    *,
    current_user: User,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    department_id: uuid.UUID | None = None,
    semester: int | None = None,
    student_status: str | None = None,
    include_deleted: bool = False,
    sort_by: str = "full_name",
    sort_order: str = "asc",
    dsa_sort: SortAlgorithmName | None = None,
    min_cgpa: float | None = None,
    max_cgpa: float | None = None,
) -> StudentDsaQueryResponse:
    """List students with server-side pagination, optional BST CGPA range, and custom DSA sort."""
    stmt, has_scope = _apply_student_filters(
        select(Student),
        current_user=current_user,
        search=search,
        department_id=department_id,
        semester=semester,
        student_status=student_status,
        include_deleted=include_deleted,
    )
    if not has_scope:
        return StudentDsaQueryResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)

    # When BST range filter or explicit DSA sorting is requested, run manual DSA structures/algorithms
    if dsa_sort is not None or min_cgpa is not None or max_cgpa is not None:
        records = list((await db.execute(stmt)).scalars().all())
        metrics_out: DsaMetricsOut | None = None

        if min_cgpa is not None or max_cgpa is not None:
            low = min_cgpa if min_cgpa is not None else 0.0
            high = max_cgpa if max_cgpa is not None else 4.0
            if low > high:
                raise AppException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    code="INVALID_CGPA_RANGE",
                    message="min_cgpa must be <= max_cgpa.",
                )
            bst: BinarySearchTree[Student] = BinarySearchTree()
            for stu in records:
                bst.insert(float(stu.cgpa), stu)
            records, visited = bst.range_query(low, high)
            metrics_out = DsaMetricsOut(
                algorithm="bst_range_query",
                comparisons=visited,
                swaps=0,
                steps=visited,
                execution_time_ms=0.0,
                input_size=len(bst),
            )

        if dsa_sort is not None:
            allowed_sort_fields = {"full_name", "student_code", "cgpa", "enrollment_date"}
            field = sort_by if sort_by in allowed_sort_fields else "full_name"
            res = run_sort_algorithm(
                records,
                algorithm=dsa_sort,
                key_fn=make_student_key_fn(field),
                ascending=(sort_order != "desc"),
            )
            records = res.data
            metrics_out = _metrics_to_out(res.metrics)

        total = len(records)
        start_idx = (page - 1) * page_size
        page_items = records[start_idx : start_idx + page_size]
        return StudentDsaQueryResponse(
            items=[StudentOut.model_validate(s) for s in page_items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=math.ceil(total / page_size) if total else 0,
            metrics=metrics_out,
        )

    # Default SQL server-side pagination & sorting (avoids loading full table on normal browsing)
    from sqlalchemy import func

    count_stmt, _ = _apply_student_filters(
        select(func.count(Student.id)),
        current_user=current_user,
        search=search,
        department_id=department_id,
        semester=semester,
        student_status=student_status,
        include_deleted=include_deleted,
    )
    total = int((await db.execute(count_stmt)).scalar_one())

    sort_col_map = {
        "full_name": Student.full_name,
        "student_code": Student.student_code,
        "registration_number": Student.registration_number,
        "cgpa": Student.cgpa,
        "enrollment_date": Student.enrollment_date,
        "created_at": Student.created_at,
    }
    col = sort_col_map.get(sort_by, Student.created_at)
    ordered_col = col.desc() if sort_order == "desc" else col.asc()

    rows = (
        await db.execute(
            stmt.order_by(ordered_col).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return StudentDsaQueryResponse(
        items=[StudentOut.model_validate(s) for s in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
        metrics=None,
    )


async def lookup_student_dsa(
    db: AsyncSession,
    *,
    current_user: User,
    query_value: str,
    method: str = "hash",
    field: str = "student_code",
) -> StudentLookupResponse:
    """Perform student lookup using custom HashTable, BinarySearch, or LinearSearch."""
    stmt, has_scope = _apply_student_filters(
        select(Student).where(Student.is_deleted.is_(False)),
        current_user=current_user,
    )
    if not has_scope:
        return StudentLookupResponse(
            student=None,
            metrics=DsaMetricsOut(
                algorithm=method,
                comparisons=0,
                swaps=0,
                steps=0,
                execution_time_ms=0.0,
                input_size=0,
            ),
        )

    students = list((await db.execute(stmt)).scalars().all())
    target_field = field if field in ("student_code", "registration_number", "full_name") else "student_code"

    if method == "hash":
        table: HashTable[Student] = HashTable(initial_capacity=max(16, len(students) * 2))
        for s in students:
            table.insert(str(getattr(s, target_field)).strip().upper(), s)
        import time

        t0 = time.perf_counter()
        found, probes = table.search(query_value.strip().upper())
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 4)
        return StudentLookupResponse(
            student=StudentOut.model_validate(found) if found else None,
            metrics=DsaMetricsOut(
                algorithm="hash_table_lookup",
                comparisons=probes,
                swaps=0,
                steps=probes,
                execution_time_ms=elapsed_ms,
                input_size=len(students),
            ),
        )

    key_fn = make_student_key_fn(target_field)
    if method in ("binary_iterative", "binary_recursive"):
        sorted_res = merge_sort(students, key_fn=key_fn, ascending=True)
        fn = binary_search_iterative if method == "binary_iterative" else binary_search_recursive
        res = fn(sorted_res.data, query_value.strip(), key_fn=key_fn)
    else:
        res = linear_search(students, query_value.strip(), key_fn=key_fn)

    return StudentLookupResponse(
        student=StudentOut.model_validate(res.data) if res.data else None,
        metrics=_metrics_to_out(res.metrics),
    )


async def get_student_by_id(
    db: AsyncSession,
    *,
    student_id: uuid.UUID,
    current_user: User,
    include_deleted: bool = False,
) -> Student:
    stmt = select(Student).where(Student.id == student_id)
    if not include_deleted:
        stmt = stmt.where(Student.is_deleted.is_(False))
    student = (await db.execute(stmt)).scalar_one_or_none()
    if student is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="STUDENT_NOT_FOUND",
            message="Student record not found.",
        )
    assert_department_access(current_user, student.department_id)
    return student


async def _validate_student_uniqueness(
    db: AsyncSession,
    *,
    student_code: str,
    registration_number: str,
    email: str,
    exclude_id: uuid.UUID | None = None,
) -> None:
    conditions = (
        (Student.student_code == student_code)
        | (Student.registration_number == registration_number)
        | (Student.email == email)
    )
    stmt = select(Student).where(conditions)
    if exclude_id is not None:
        stmt = stmt.where(Student.id != exclude_id)
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing is not None:
        if existing.student_code == student_code:
            msg = f"Student ID '{student_code}' is already registered."
        elif existing.registration_number == registration_number:
            msg = f"Registration number '{registration_number}' is already registered."
        else:
            msg = f"Email '{email}' is already registered to another student."
        raise AppException(
            status_code=status.HTTP_409_CONFLICT,
            code="DUPLICATE_STUDENT",
            message=msg,
        )


async def create_student(
    db: AsyncSession,
    *,
    payload: StudentCreate,
    current_user: User,
    ip_address: str | None,
) -> Student:
    assert_department_access(current_user, payload.department_id)
    dept = (
        await db.execute(select(Department).where(Department.id == payload.department_id))
    ).scalar_one_or_none()
    if dept is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="DEPARTMENT_NOT_FOUND",
            message="Department not found.",
        )

    s_code = payload.student_code.strip().upper()
    reg_no = payload.registration_number.strip().upper()
    email = payload.email.strip().lower()
    await _validate_student_uniqueness(
        db, student_code=s_code, registration_number=reg_no, email=email
    )

    student = Student(
        student_code=s_code,
        registration_number=reg_no,
        full_name=payload.full_name.strip(),
        father_name=payload.father_name.strip(),
        email=email,
        phone=payload.phone.strip(),
        department_id=payload.department_id,
        semester=payload.semester,
        section=payload.section.strip().upper(),
        date_of_birth=payload.date_of_birth,
        gender=payload.gender.strip() if payload.gender else None,
        address=payload.address.strip(),
        enrollment_date=payload.enrollment_date,
        status=payload.status,
    )
    db.add(student)
    await db.flush()
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="CREATE",
        entity="student",
        entity_id=student.id,
        details={"student_code": student.student_code, "full_name": student.full_name},
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(student)
    return student


async def update_student(
    db: AsyncSession,
    *,
    student_id: uuid.UUID,
    payload: StudentUpdate,
    current_user: User,
    ip_address: str | None,
) -> Student:
    student = await get_student_by_id(db, student_id=student_id, current_user=current_user)
    if payload.department_id is not None:
        assert_department_access(current_user, payload.department_id)
        dept = (
            await db.execute(select(Department).where(Department.id == payload.department_id))
        ).scalar_one_or_none()
        if dept is None:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="DEPARTMENT_NOT_FOUND",
                message="Department not found.",
            )

    prev_snapshot = _student_snapshot(student)

    new_code = payload.student_code.strip().upper() if payload.student_code else student.student_code
    new_reg = (
        payload.registration_number.strip().upper()
        if payload.registration_number
        else student.registration_number
    )
    new_email = payload.email.strip().lower() if payload.email else student.email

    await _validate_student_uniqueness(
        db,
        student_code=new_code,
        registration_number=new_reg,
        email=new_email,
        exclude_id=student.id,
    )

    student.student_code = new_code
    student.registration_number = new_reg
    student.email = new_email
    if payload.full_name is not None:
        student.full_name = payload.full_name.strip()
    if payload.father_name is not None:
        student.father_name = payload.father_name.strip()
    if payload.phone is not None:
        student.phone = payload.phone.strip()
    if payload.department_id is not None:
        student.department_id = payload.department_id
    if payload.semester is not None:
        student.semester = payload.semester
    if payload.section is not None:
        student.section = payload.section.strip().upper()
    if payload.date_of_birth is not None:
        student.date_of_birth = payload.date_of_birth
    if payload.gender is not None:
        student.gender = payload.gender.strip()
    if payload.address is not None:
        student.address = payload.address.strip()
    if payload.enrollment_date is not None:
        student.enrollment_date = payload.enrollment_date
    if payload.status is not None:
        student.status = payload.status

    db.add(
        UndoAction(
            user_id=current_user.id,
            entity="student",
            entity_id=student.id,
            action_type="UPDATE",
            previous_state=prev_snapshot,
        )
    )
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="UPDATE",
        entity="student",
        entity_id=student.id,
        details=payload.model_dump(exclude_none=True, mode="json"),
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(student)
    return student


async def soft_delete_student(
    db: AsyncSession,
    *,
    student_id: uuid.UUID,
    current_user: User,
    ip_address: str | None,
) -> Student:
    student = await get_student_by_id(db, student_id=student_id, current_user=current_user)
    prev_snapshot = _student_snapshot(student)
    student.is_deleted = True
    student.deleted_at = datetime.now(timezone.utc)
    student.deleted_by = current_user.id

    db.add(
        UndoAction(
            user_id=current_user.id,
            entity="student",
            entity_id=student.id,
            action_type="SOFT_DELETE",
            previous_state=prev_snapshot,
        )
    )
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="SOFT_DELETE",
        entity="student",
        entity_id=student.id,
        details={"student_code": student.student_code},
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(student)
    return student


async def restore_student(
    db: AsyncSession,
    *,
    student_id: uuid.UUID,
    current_user: User,
    ip_address: str | None,
) -> Student:
    student = await get_student_by_id(
        db, student_id=student_id, current_user=current_user, include_deleted=True
    )
    student.is_deleted = False
    student.deleted_at = None
    student.deleted_by = None
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="RESTORE",
        entity="student",
        entity_id=student.id,
        details={"student_code": student.student_code},
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(student)
    return student


async def undo_last_student_action(
    db: AsyncSession,
    *,
    current_user: User,
    ip_address: str | None,
) -> Student:
    """Use manual ArrayStack over persisted undo_actions to revert the latest edit/delete."""
    actions = list(
        (
            await db.execute(
                select(UndoAction)
                .where(
                    UndoAction.user_id == current_user.id,
                    UndoAction.entity == "student",
                    UndoAction.is_undone.is_(False),
                )
                .order_by(UndoAction.created_at.asc())
            )
        )
        .scalars()
        .all()
    )
    if not actions:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="UNDO_STACK_EMPTY",
            message="No student edits or soft-deletes available to undo.",
        )

    stack: ArrayStack[UndoAction] = ArrayStack()
    for action in actions:
        stack.push(action)

    last_action = stack.pop()
    student = (
        await db.execute(select(Student).where(Student.id == last_action.entity_id))
    ).scalar_one_or_none()
    if student is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="STUDENT_NOT_FOUND",
            message="Target student record no longer exists.",
        )

    prev = last_action.previous_state
    student.student_code = prev["student_code"]
    student.registration_number = prev["registration_number"]
    student.full_name = prev["full_name"]
    student.father_name = prev["father_name"]
    student.email = prev["email"]
    student.phone = prev["phone"]
    student.department_id = uuid.UUID(prev["department_id"])
    student.semester = int(prev["semester"])
    student.section = prev["section"]
    student.date_of_birth = date.fromisoformat(prev["date_of_birth"])
    student.gender = prev.get("gender")
    student.address = prev["address"]
    student.enrollment_date = date.fromisoformat(prev["enrollment_date"])
    student.status = prev["status"]
    student.is_deleted = bool(prev.get("is_deleted", False))
    if not student.is_deleted:
        student.deleted_at = None
        student.deleted_by = None

    last_action.is_undone = True
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="UNDO",
        entity="student",
        entity_id=student.id,
        details={"reverted_action": last_action.action_type},
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(student)
    return student


async def export_students_csv(
    db: AsyncSession,
    *,
    current_user: User,
    department_id: uuid.UUID | None = None,
    student_status: str | None = None,
) -> str:
    stmt, has_scope = _apply_student_filters(
        select(Student),
        current_user=current_user,
        department_id=department_id,
        student_status=student_status,
    )
    students = list((await db.execute(stmt.order_by(Student.student_code.asc()))).scalars().all()) if has_scope else []

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "student_code",
            "registration_number",
            "full_name",
            "father_name",
            "email",
            "phone",
            "department_code",
            "semester",
            "section",
            "date_of_birth",
            "gender",
            "address",
            "enrollment_date",
            "status",
            "cgpa",
        ]
    )
    for s in students:
        writer.writerow(
            [
                s.student_code,
                s.registration_number,
                s.full_name,
                s.father_name,
                s.email,
                s.phone,
                s.department.code,
                s.semester,
                s.section,
                s.date_of_birth.isoformat(),
                s.gender or "",
                s.address,
                s.enrollment_date.isoformat(),
                s.status,
                f"{s.cgpa:.2f}",
            ]
        )
    return buf.getvalue()


async def _process_csv_rows(
    db: AsyncSession,
    *,
    rows: list[dict[str, str]],
    current_user: User,
    ip_address: str | None,
) -> StudentCsvImportReport:
    depts = {d.code.upper(): d for d in (await db.execute(select(Department))).scalars().all()}
    errors: list[CsvRowError] = []
    imported = 0

    for idx, row in enumerate(rows, start=2):
        s_code = (row.get("student_code") or "").strip().upper()
        try:
            dept_code = (row.get("department_code") or "").strip().upper()
            if dept_code not in depts:
                raise ValueError(f"Unknown department_code '{dept_code}'.")
            payload = StudentCreate(
                student_code=s_code,
                registration_number=(row.get("registration_number") or "").strip().upper(),
                full_name=(row.get("full_name") or "").strip(),
                father_name=(row.get("father_name") or "").strip(),
                email=(row.get("email") or "").strip().lower(),
                phone=(row.get("phone") or "").strip(),
                department_id=depts[dept_code].id,
                semester=int((row.get("semester") or "1").strip()),
                section=(row.get("section") or "A").strip().upper(),
                date_of_birth=date.fromisoformat((row.get("date_of_birth") or "").strip()),
                gender=(row.get("gender") or "").strip() or None,
                address=(row.get("address") or "").strip(),
                enrollment_date=date.fromisoformat((row.get("enrollment_date") or "").strip()),
                status=(row.get("status") or "Active").strip(),  # type: ignore[arg-type]
            )
            await _validate_student_uniqueness(
                db,
                student_code=payload.student_code,
                registration_number=payload.registration_number,
                email=payload.email,
            )
            student = Student(
                student_code=payload.student_code,
                registration_number=payload.registration_number,
                full_name=payload.full_name,
                father_name=payload.father_name,
                email=payload.email,
                phone=payload.phone,
                department_id=payload.department_id,
                semester=payload.semester,
                section=payload.section,
                date_of_birth=payload.date_of_birth,
                gender=payload.gender,
                address=payload.address,
                enrollment_date=payload.enrollment_date,
                status=payload.status,
            )
            db.add(student)
            await db.flush()
            imported += 1
        except Exception as exc:
            err_msg = exc.message if isinstance(exc, AppException) else str(exc)
            errors.append(
                CsvRowError(row_number=idx, student_code=s_code or None, error=err_msg)
            )

    await record_audit_log(
        db,
        user_id=current_user.id,
        action="IMPORT",
        entity="student",
        details={"total": len(rows), "imported": imported, "failed": len(errors)},
        ip_address=ip_address,
    )
    await db.commit()
    return StudentCsvImportReport(
        total_rows=len(rows),
        imported_count=imported,
        failed_count=len(errors),
        errors=errors,
    )


async def import_students_csv(
    db: AsyncSession,
    *,
    csv_text: str,
    current_user: User,
    ip_address: str | None,
) -> StudentCsvImportReport:
    reader = csv.DictReader(io.StringIO(csv_text))
    rows = [dict(r) for r in reader]
    if not rows:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="EMPTY_CSV",
            message="CSV file contains no data rows.",
        )
    return await _process_csv_rows(db, rows=rows, current_user=current_user, ip_address=ip_address)


async def enqueue_import_job(
    db: AsyncSession,
    *,
    csv_text: str,
    current_user: User,
) -> ImportJob:
    reader = csv.DictReader(io.StringIO(csv_text))
    rows = [dict(r) for r in reader]
    if not rows:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="EMPTY_CSV",
            message="CSV file contains no data rows.",
        )
    job = ImportJob(
        submitted_by=current_user.id,
        job_type="STUDENT_CSV_IMPORT",
        payload={"rows": rows},
        status="Pending",
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return job


async def process_import_queue_fifo(
    db: AsyncSession,
    *,
    current_user: User,
    ip_address: str | None,
) -> list[ImportJob]:
    """Load pending import_jobs into manual LinkedQueue and process strictly FIFO."""
    pending = list(
        (
            await db.execute(
                select(ImportJob)
                .where(ImportJob.status == "Pending")
                .order_by(ImportJob.created_at.asc())
            )
        )
        .scalars()
        .all()
    )
    queue: LinkedQueue[ImportJob] = LinkedQueue()
    for job in pending:
        queue.enqueue(job)

    processed: list[ImportJob] = []
    while not queue.is_empty():
        job = queue.dequeue()
        job.status = "Processing"
        await db.flush()
        try:
            rows = job.payload.get("rows", [])
            report = await _process_csv_rows(
                db, rows=rows, current_user=current_user, ip_address=ip_address
            )
            job.status = "Completed"
            job.result_summary = report.model_dump()
        except Exception as exc:
            job.status = "Failed"
            job.result_summary = {"error": str(exc)}
        job.processed_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(job)
        processed.append(job)

    return processed
