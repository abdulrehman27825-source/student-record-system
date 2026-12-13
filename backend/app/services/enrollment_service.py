from decimal import Decimal
import uuid

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.grading import compute_grade, compute_weighted_gpa
from backend.app.dependencies import assert_department_access, get_scoped_department_ids
from backend.app.exceptions import AppException
from backend.app.models.course import Course
from backend.app.models.enrollment import Enrollment, Mark
from backend.app.models.student import Student
from backend.app.models.user import User
from backend.app.schemas.course import CourseSummaryOut
from backend.app.schemas.enrollment import (
    EnrollmentCreate,
    EnrollmentOut,
    MarkOut,
    MarkUpsert,
    SemesterGpaSummary,
    StudentTranscriptOut,
)
from backend.app.services.audit_service import record_audit_log
from backend.app.services.course_service import build_course_prerequisite_graph


def serialize_enrollment(enr: Enrollment, student: Student) -> EnrollmentOut:
    return EnrollmentOut(
        id=enr.id,
        student_id=enr.student_id,
        student_code=student.student_code,
        student_name=student.full_name,
        department_code=student.department.code,
        course_id=enr.course_id,
        course=CourseSummaryOut.model_validate(enr.course),
        semester=enr.semester,
        academic_term=enr.academic_term,
        status=enr.status,
        enrolled_at=enr.enrolled_at,
        mark=MarkOut.model_validate(enr.mark) if enr.mark else None,
    )


async def recalculate_student_cgpa(db: AsyncSession, student: Student) -> Decimal:
    """Recompute student's cumulative GPA across all graded non-dropped enrollments."""
    rows = (
        await db.execute(
            select(Enrollment)
            .where(Enrollment.student_id == student.id, Enrollment.status != "Dropped")
        )
    ).scalars().all()
    items: list[tuple[Decimal, int]] = []
    for enr in rows:
        if enr.mark is not None:
            items.append((enr.mark.grade_points, enr.course.credit_hours))
    cgpa = compute_weighted_gpa(items)
    student.cgpa = cgpa
    return cgpa


async def list_enrollments(
    db: AsyncSession,
    *,
    current_user: User,
    page: int = 1,
    page_size: int = 20,
    student_id: uuid.UUID | None = None,
    course_id: uuid.UUID | None = None,
    department_id: uuid.UUID | None = None,
    academic_term: str | None = None,
) -> tuple[list[tuple[Enrollment, Student]], int]:
    stmt = select(Enrollment, Student).join(Student, Enrollment.student_id == Student.id).where(
        Student.is_deleted.is_(False)
    )
    count_stmt = (
        select(func.count(Enrollment.id))
        .join(Student, Enrollment.student_id == Student.id)
        .where(Student.is_deleted.is_(False))
    )

    scoped_depts = get_scoped_department_ids(current_user)
    if scoped_depts is not None:
        if not scoped_depts:
            return [], 0
        stmt = stmt.where(Student.department_id.in_(scoped_depts))
        count_stmt = count_stmt.where(Student.department_id.in_(scoped_depts))

    if student_id is not None:
        stmt = stmt.where(Enrollment.student_id == student_id)
        count_stmt = count_stmt.where(Enrollment.student_id == student_id)
    if course_id is not None:
        stmt = stmt.where(Enrollment.course_id == course_id)
        count_stmt = count_stmt.where(Enrollment.course_id == course_id)
    if department_id is not None:
        stmt = stmt.where(Student.department_id == department_id)
        count_stmt = count_stmt.where(Student.department_id == department_id)
    if academic_term:
        stmt = stmt.where(Enrollment.academic_term == academic_term.strip())
        count_stmt = count_stmt.where(Enrollment.academic_term == academic_term.strip())

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Enrollment.enrolled_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return [(row[0], row[1]) for row in rows], int(total)


async def enroll_student(
    db: AsyncSession,
    *,
    payload: EnrollmentCreate,
    current_user: User,
    ip_address: str | None,
) -> tuple[Enrollment, Student]:
    student = (
        await db.execute(
            select(Student).where(Student.id == payload.student_id, Student.is_deleted.is_(False))
        )
    ).scalar_one_or_none()
    if student is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="STUDENT_NOT_FOUND",
            message="Student not found.",
        )
    assert_department_access(current_user, student.department_id)

    course = (await db.execute(select(Course).where(Course.id == payload.course_id))).scalar_one_or_none()
    if course is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="COURSE_NOT_FOUND",
            message="Course not found.",
        )

    term = payload.academic_term.strip()
    duplicate = (
        await db.execute(
            select(Enrollment).where(
                Enrollment.student_id == student.id,
                Enrollment.course_id == course.id,
                Enrollment.academic_term == term,
            )
        )
    ).scalar_one_or_none()
    if duplicate is not None:
        raise AppException(
            status_code=status.HTTP_409_CONFLICT,
            code="DUPLICATE_ENROLLMENT",
            message=f"Student is already enrolled in {course.course_code} for {term}.",
        )

    # Validate prerequisite chain via Graph DSA
    graph, courses_by_id = await build_course_prerequisite_graph(db)
    if not graph.has_cycle():
        # Find direct prerequisites (incoming edges to course.id)
        required_prereq_ids = [p.id for p in course.prerequisites]
        if required_prereq_ids:
            passed_enrollments = (
                await db.execute(
                    select(Enrollment).where(
                        Enrollment.student_id == student.id,
                        Enrollment.course_id.in_(required_prereq_ids),
                        Enrollment.status == "Completed",
                    )
                )
            ).scalars().all()
            passed_course_ids = {
                e.course_id
                for e in passed_enrollments
                if e.mark is not None and e.mark.grade_points > Decimal("0.00")
            }
            missing = [
                courses_by_id[str(pid)].course_code
                for pid in required_prereq_ids
                if pid not in passed_course_ids and str(pid) in courses_by_id
            ]
            if missing:
                raise AppException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    code="PREREQUISITES_NOT_MET",
                    message=f"Missing completed prerequisite(s): {', '.join(missing)}.",
                    details={"missing_prerequisites": missing},
                )

    enrollment = Enrollment(
        student_id=student.id,
        course_id=course.id,
        semester=payload.semester,
        academic_term=term,
        status="Enrolled",
    )
    db.add(enrollment)
    await db.flush()
    await record_audit_log(
        db,
        user_id=current_user.id,
        action="CREATE",
        entity="enrollment",
        entity_id=enrollment.id,
        details={
            "student_code": student.student_code,
            "course_code": course.course_code,
            "academic_term": term,
        },
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(enrollment)
    return enrollment, student


async def upsert_enrollment_marks(
    db: AsyncSession,
    *,
    enrollment_id: uuid.UUID,
    payload: MarkUpsert,
    current_user: User,
    ip_address: str | None,
) -> tuple[Enrollment, Student]:
    enrollment = (
        await db.execute(select(Enrollment).where(Enrollment.id == enrollment_id))
    ).scalar_one_or_none()
    if enrollment is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ENROLLMENT_NOT_FOUND",
            message="Enrollment record not found.",
        )

    student = (
        await db.execute(select(Student).where(Student.id == enrollment.student_id))
    ).scalar_one()
    assert_department_access(current_user, student.department_id)

    total = payload.midterm_marks + payload.sessional_marks + payload.final_marks
    letter, points = compute_grade(total)

    if enrollment.mark is None:
        mark = Mark(
            enrollment_id=enrollment.id,
            midterm_marks=payload.midterm_marks,
            sessional_marks=payload.sessional_marks,
            final_marks=payload.final_marks,
            total_marks=total,
            grade_letter=letter,
            grade_points=points,
            graded_by=current_user.id,
        )
        db.add(mark)
    else:
        enrollment.mark.midterm_marks = payload.midterm_marks
        enrollment.mark.sessional_marks = payload.sessional_marks
        enrollment.mark.final_marks = payload.final_marks
        enrollment.mark.total_marks = total
        enrollment.mark.grade_letter = letter
        enrollment.mark.grade_points = points
        enrollment.mark.graded_by = current_user.id

    enrollment.status = "Completed"
    await db.flush()
    await db.refresh(enrollment)
    new_cgpa = await recalculate_student_cgpa(db, student)

    await record_audit_log(
        db,
        user_id=current_user.id,
        action="UPDATE",
        entity="marks",
        entity_id=enrollment.id,
        details={
            "student_code": student.student_code,
            "course_code": enrollment.course.course_code,
            "total_marks": float(total),
            "grade": letter,
            "updated_cgpa": float(new_cgpa),
        },
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(enrollment)
    return enrollment, student


async def get_student_transcript(
    db: AsyncSession,
    *,
    student_id: uuid.UUID,
    current_user: User,
) -> StudentTranscriptOut:
    student = (
        await db.execute(
            select(Student).where(Student.id == student_id, Student.is_deleted.is_(False))
        )
    ).scalar_one_or_none()
    if student is None:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            code="STUDENT_NOT_FOUND",
            message="Student not found.",
        )
    assert_department_access(current_user, student.department_id)

    enrollments = list(
        (
            await db.execute(
                select(Enrollment)
                .where(Enrollment.student_id == student.id)
                .order_by(Enrollment.semester.asc(), Enrollment.enrolled_at.asc())
            )
        )
        .scalars()
        .all()
    )

    by_sem: dict[int, list[tuple[Decimal, int]]] = {}
    sem_counts: dict[int, int] = {}
    for enr in enrollments:
        sem_counts[enr.semester] = sem_counts.get(enr.semester, 0) + 1
        if enr.mark is not None and enr.status != "Dropped":
            by_sem.setdefault(enr.semester, []).append((enr.mark.grade_points, enr.course.credit_hours))

    semesters = [
        SemesterGpaSummary(
            semester=sem,
            total_credits=sum(c for _, c in by_sem.get(sem, [])),
            semester_gpa=compute_weighted_gpa(by_sem.get(sem, [])),
            courses_count=sem_counts[sem],
        )
        for sem in sorted(sem_counts.keys())
    ]

    return StudentTranscriptOut(
        student_id=student.id,
        student_code=student.student_code,
        full_name=student.full_name,
        cgpa=student.cgpa,
        semesters=semesters,
        enrollments=[serialize_enrollment(e, student) for e in enrollments],
    )
