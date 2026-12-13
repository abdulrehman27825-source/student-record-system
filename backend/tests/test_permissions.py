from datetime import date
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Student, User
from backend.tests.conftest import auth_headers


@pytest.mark.asyncio
async def test_viewer_and_teacher_rbac_enforcement(
    client: AsyncClient,
    db_session: AsyncSession,
    seeded_env: dict,
) -> None:
    viewer: User = seeded_env["viewer"]
    teacher: User = seeded_env["teacher"]
    cs_dept = seeded_env["cs_dept"]
    ee_dept = seeded_env["ee_dept"]

    # Seed one CS student and one EE student
    cs_student = Student(
        student_code="STD-CS-01",
        registration_number="2026-CS-001",
        full_name="CS Student",
        father_name="Parent A",
        email="cs.stu@srms.test",
        phone="+92-300-1234567",
        department_id=cs_dept.id,
        semester=3,
        section="A",
        date_of_birth=date(2005, 1, 1),
        address="Campus Road",
        enrollment_date=date(2025, 9, 1),
        status="Active",
    )
    ee_student = Student(
        student_code="STD-EE-01",
        registration_number="2026-EE-001",
        full_name="EE Student",
        father_name="Parent B",
        email="ee.stu@srms.test",
        phone="+92-300-7654321",
        department_id=ee_dept.id,
        semester=3,
        section="A",
        date_of_birth=date(2005, 2, 2),
        address="Campus Road",
        enrollment_date=date(2025, 9, 1),
        status="Active",
    )
    db_session.add_all([cs_student, ee_student])
    await db_session.commit()

    viewer_hdrs = auth_headers(viewer, "viewer")
    teacher_hdrs = auth_headers(teacher, "teacher")

    # 1. Viewer can read students & dashboard
    assert (await client.get("/api/v1/students", headers=viewer_hdrs)).status_code == 200
    assert (await client.get("/api/v1/dashboard", headers=viewer_hdrs)).status_code == 200

    # 2. Viewer is BLOCKED from creating, updating, deleting students, managing courses/users, audit logs
    create_payload = {
        "student_code": "STD-NEW-99",
        "registration_number": "2026-CS-099",
        "full_name": "Blocked Student",
        "father_name": "Father",
        "email": "blocked@srms.test",
        "phone": "+92-300-0000099",
        "department_id": str(cs_dept.id),
        "semester": 1,
        "section": "A",
        "date_of_birth": "2006-01-01",
        "address": "Street 1",
        "enrollment_date": "2026-09-01",
        "status": "Active",
    }
    assert (await client.post("/api/v1/students", json=create_payload, headers=viewer_hdrs)).status_code == 403
    assert (await client.patch(f"/api/v1/students/{cs_student.id}", json={"full_name": "X"}, headers=viewer_hdrs)).status_code == 403
    assert (await client.delete(f"/api/v1/students/{cs_student.id}", headers=viewer_hdrs)).status_code == 403
    assert (await client.get("/api/v1/audit-logs", headers=viewer_hdrs)).status_code == 403
    assert (await client.get("/api/v1/users", headers=viewer_hdrs)).status_code == 403

    # 3. Teacher is scoped to CS: can read/create CS student, BLOCKED from EE student, delete, audit logs, and users
    assert (await client.get(f"/api/v1/students/{cs_student.id}", headers=teacher_hdrs)).status_code == 200
    assert (await client.get(f"/api/v1/students/{ee_student.id}", headers=teacher_hdrs)).status_code == 403
    assert (await client.delete(f"/api/v1/students/{cs_student.id}", headers=teacher_hdrs)).status_code == 403
    assert (await client.get("/api/v1/audit-logs", headers=teacher_hdrs)).status_code == 403
    assert (await client.get("/api/v1/users", headers=teacher_hdrs)).status_code == 403
    assert (
        await client.post(
            "/api/v1/students",
            json={**create_payload, "department_id": str(ee_dept.id)},
            headers=teacher_hdrs,
        )
    ).status_code == 403
