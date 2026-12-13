from datetime import date, datetime, time, timezone
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.permissions import Permission, has_permission
from backend.app.dependencies import assert_department_access, get_scoped_department_ids
from backend.app.models.audit_log import AuditLog
from backend.app.models.department import Department
from backend.app.models.enrollment import Enrollment, Mark
from backend.app.models.student import Student
from backend.app.models.user import User
from backend.app.schemas.dashboard import (
    DashboardKpiCards,
    DashboardResponse,
    DepartmentStatOut,
    GradeDistributionOut,
    RecentActivityOut,
    RecentStudentOut,
    SemesterStatOut,
    TopPerformerOut,
    TrendPointOut,
)
from dsa.heap import MaxHeap


async def get_dashboard_analytics(
    db: AsyncSession,
    *,
    current_user: User,
    department_id: uuid.UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> DashboardResponse:
    """Compute real database analytics and extract top performers using manual MaxHeap."""
    if department_id is not None:
        assert_department_access(current_user, department_id)

    scoped_depts = get_scoped_department_ids(current_user)

    student_stmt = select(Student).where(Student.is_deleted.is_(False))
    if scoped_depts is not None:
        if not scoped_depts:
            student_stmt = student_stmt.where(Student.id == None)  # noqa: E711
        else:
            student_stmt = student_stmt.where(Student.department_id.in_(scoped_depts))
    if department_id is not None:
        student_stmt = student_stmt.where(Student.department_id == department_id)
    if date_from is not None:
        student_stmt = student_stmt.where(Student.enrollment_date >= date_from)
    if date_to is not None:
        student_stmt = student_stmt.where(Student.enrollment_date <= date_to)

    students = list((await db.execute(student_stmt)).scalars().all())
    student_ids = [s.id for s in students]

    total_students = len(students)
    active_students = sum(1 for s in students if s.status == "Active")
    inactive_students = sum(1 for s in students if s.status in ("Inactive", "Suspended"))
    avg_cgpa = round(sum(float(s.cgpa) for s in students) / total_students, 2) if total_students else 0.0

    # Departments count
    dept_stmt = select(Department)
    if scoped_depts is not None:
        dept_stmt = dept_stmt.where(Department.id.in_(scoped_depts)) if scoped_depts else dept_stmt.where(Department.id == None)  # noqa: E711
    departments = list((await db.execute(dept_stmt.order_by(Department.code))).scalars().all())

    # Enrollments & Marks scoped to filtered students
    enrollments: list[Enrollment] = []
    if student_ids:
        enr_stmt = select(Enrollment).where(Enrollment.student_id.in_(student_ids))
        if date_from is not None:
            dt_from = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
            enr_stmt = enr_stmt.where(Enrollment.enrolled_at >= dt_from)
        if date_to is not None:
            dt_to = datetime.combine(date_to, time.max, tzinfo=timezone.utc)
            enr_stmt = enr_stmt.where(Enrollment.enrolled_at <= dt_to)
        enrollments = list((await db.execute(enr_stmt)).scalars().all())

    marks = [e.mark for e in enrollments if e.mark is not None]
    avg_marks = round(sum(float(m.total_marks) for m in marks) / len(marks), 2) if marks else 0.0

    # Top-N performing students via manual MaxHeap
    heap: MaxHeap[Student] = MaxHeap(key_fn=lambda stu: float(stu.cgpa))
    heap.heapify(students)
    top_students = heap.top_n(5)
    top_performers = [
        TopPerformerOut(
            id=s.id,
            student_code=s.student_code,
            full_name=s.full_name,
            department_code=s.department.code,
            semester=s.semester,
            cgpa=s.cgpa,
        )
        for s in top_students
    ]

    # Department-wise breakdown
    by_dept: dict[str, list[Student]] = {}
    for s in students:
        by_dept.setdefault(s.department.code, []).append(s)
    dept_stats = [
        DepartmentStatOut(
            department_code=d.code,
            department_name=d.name,
            student_count=len(by_dept.get(d.code, [])),
            average_cgpa=round(
                sum(float(x.cgpa) for x in by_dept[d.code]) / len(by_dept[d.code]), 2
            )
            if by_dept.get(d.code)
            else 0.0,
        )
        for d in departments
    ]

    # Semester-wise breakdown
    by_sem: dict[int, list[Student]] = {}
    for s in students:
        by_sem.setdefault(s.semester, []).append(s)
    semester_stats = [
        SemesterStatOut(
            semester=f"Sem {sem}",
            student_count=len(by_sem[sem]),
            average_cgpa=round(sum(float(x.cgpa) for x in by_sem[sem]) / len(by_sem[sem]), 2),
        )
        for sem in sorted(by_sem.keys())
    ]

    # Academic grade distribution
    grade_order = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F"]
    grade_counts: dict[str, int] = {g: 0 for g in grade_order}
    for m in marks:
        grade_counts[m.grade_letter] = grade_counts.get(m.grade_letter, 0) + 1
    grade_distribution = [
        GradeDistributionOut(grade=g, count=grade_counts[g]) for g in grade_order if grade_counts[g] > 0
    ]

    # Monthly trend (registrations & enrollments by YYYY-MM)
    trend_map: dict[str, dict[str, int]] = {}
    for s in students:
        ym = s.enrollment_date.strftime("%Y-%m")
        trend_map.setdefault(ym, {"registrations": 0, "enrollments": 0})
        trend_map[ym]["registrations"] += 1
    for e in enrollments:
        ym = e.enrolled_at.strftime("%Y-%m")
        trend_map.setdefault(ym, {"registrations": 0, "enrollments": 0})
        trend_map[ym]["enrollments"] += 1
    enrollment_trend = [
        TrendPointOut(
            period=period,
            registrations=trend_map[period]["registrations"],
            enrollments=trend_map[period]["enrollments"],
        )
        for period in sorted(trend_map.keys())[-12:]
    ]

    # Recently registered & updated students
    recent_reg = sorted(students, key=lambda s: s.created_at, reverse=True)[:5]
    recent_upd = sorted(students, key=lambda s: s.updated_at, reverse=True)[:5]

    def _to_recent_student(s: Student) -> RecentStudentOut:
        return RecentStudentOut(
            id=s.id,
            student_code=s.student_code,
            full_name=s.full_name,
            department_code=s.department.code,
            status=s.status,
            cgpa=s.cgpa,
            created_at=s.created_at,
            updated_at=s.updated_at,
        )

    # Recent administrative activity from AuditLog (visible to Admins/Super Admins)
    recent_activity: list[RecentActivityOut] = []
    if has_permission(current_user.role.name, Permission.AUDIT_LOGS_READ):
        logs = (
            await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(8))
        ).scalars().all()
        recent_activity = [
            RecentActivityOut(
                id=log.id,
                actor_name=log.user.full_name if log.user else "System",
                action=log.action,
                entity=log.entity,
                entity_id=log.entity_id,
                ip_address=log.ip_address,
                created_at=log.created_at,
            )
            for log in logs
        ]

    return DashboardResponse(
        cards=DashboardKpiCards(
            total_students=total_students,
            active_students=active_students,
            inactive_students=inactive_students,
            total_departments=len(departments),
            total_enrollments=len(enrollments),
            average_marks=avg_marks,
            average_cgpa=avg_cgpa,
        ),
        top_performers=top_performers,
        top_performers_algorithm="MaxHeap (O(n) heapify + k log n extract)",
        enrollment_trend=enrollment_trend,
        department_stats=dept_stats,
        semester_stats=semester_stats,
        grade_distribution=grade_distribution,
        recent_registrations=[_to_recent_student(s) for s in recent_reg],
        recent_updates=[_to_recent_student(s) for s in recent_upd],
        recent_activity=recent_activity,
    )
