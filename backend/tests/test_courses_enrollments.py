import pytest
from httpx import AsyncClient

from backend.app.models import User
from backend.tests.conftest import auth_headers


@pytest.mark.asyncio
async def test_course_graph_cycle_and_marks_cgpa(client: AsyncClient, seeded_env: dict) -> None:
    admin: User = seeded_env["admin"]
    cs_dept = seeded_env["cs_dept"]
    hdrs = auth_headers(admin, "admin")

    c1 = (
        await client.post(
            "/api/v1/courses",
            json={
                "course_code": "CS-101",
                "title": "Programming",
                "credit_hours": 4,
                "department_id": str(cs_dept.id),
                "semester": 1,
                "prerequisite_ids": [],
            },
            headers=hdrs,
        )
    ).json()

    c2 = (
        await client.post(
            "/api/v1/courses",
            json={
                "course_code": "CS-201",
                "title": "DSA",
                "credit_hours": 4,
                "department_id": str(cs_dept.id),
                "semester": 3,
                "prerequisite_ids": [c1["id"]],
            },
            headers=hdrs,
        )
    ).json()

    # Attempting to make CS-201 a prerequisite of CS-101 creates a cycle -> blocked by Graph DSA
    cycle_res = await client.patch(
        f"/api/v1/courses/{c1['id']}",
        json={"prerequisite_ids": [c2["id"]]},
        headers=hdrs,
    )
    assert cycle_res.status_code == 400
    assert cycle_res.json()["error"]["code"] == "PREREQUISITE_CYCLE_DETECTED"

    # Create student & test prerequisite check on enrollment
    stu = (
        await client.post(
            "/api/v1/students",
            json={
                "student_code": "STD-EN-1",
                "registration_number": "2026-CS-777",
                "full_name": "Bilal Raza",
                "father_name": "Raza",
                "email": "bilal.enr@srms.test",
                "phone": "+92-300-7777777",
                "department_id": str(cs_dept.id),
                "semester": 3,
                "section": "A",
                "date_of_birth": "2005-01-01",
                "address": "Campus",
                "enrollment_date": "2026-09-01",
                "status": "Active",
            },
            headers=hdrs,
        )
    ).json()

    # Cannot enroll in CS-201 before completing CS-101
    blocked_enr = await client.post(
        "/api/v1/enrollments",
        json={
            "student_id": stu["id"],
            "course_id": c2["id"],
            "semester": 3,
            "academic_term": "Fall 2026",
        },
        headers=hdrs,
    )
    assert blocked_enr.status_code == 400
    assert blocked_enr.json()["error"]["code"] == "PREREQUISITES_NOT_MET"

    # Enroll in CS-101 and record A grade (90 total -> 4.00)
    enr1 = (
        await client.post(
            "/api/v1/enrollments",
            json={
                "student_id": stu["id"],
                "course_id": c1["id"],
                "semester": 1,
                "academic_term": "Spring 2026",
            },
            headers=hdrs,
        )
    ).json()

    graded = await client.put(
        f"/api/v1/enrollments/{enr1['id']}/marks",
        json={"midterm_marks": 27, "sessional_marks": 18, "final_marks": 45},
        headers=hdrs,
    )
    assert graded.status_code == 200
    assert graded.json()["mark"]["grade_letter"] == "A"

    # Now CS-201 enrollment succeeds!
    ok_enr = await client.post(
        "/api/v1/enrollments",
        json={
            "student_id": stu["id"],
            "course_id": c2["id"],
            "semester": 3,
            "academic_term": "Fall 2026",
        },
        headers=hdrs,
    )
    assert ok_enr.status_code == 201
