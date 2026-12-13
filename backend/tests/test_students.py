import pytest
from httpx import AsyncClient

from backend.app.models import User
from backend.tests.conftest import auth_headers


@pytest.mark.asyncio
async def test_student_crud_dsa_sort_hash_lookup_and_stack_undo(
    client: AsyncClient, seeded_env: dict
) -> None:
    admin: User = seeded_env["admin"]
    cs_dept = seeded_env["cs_dept"]
    hdrs = auth_headers(admin, "admin")

    for i, name in enumerate(["Zara Khan", "Aarav Patel"], start=1):
        res = await client.post(
            "/api/v1/students",
            json={
                "student_code": f"STD-2026-000{i}",
                "registration_number": f"2026-CS-00{i}",
                "full_name": name,
                "father_name": "Parent Name",
                "email": f"stu{i}@srms.test",
                "phone": f"+92-300-100000{i}",
                "department_id": str(cs_dept.id),
                "semester": 3,
                "section": "A",
                "date_of_birth": "2005-05-05",
                "address": "University Road",
                "enrollment_date": "2026-09-01",
                "status": "Active",
            },
            headers=hdrs,
        )
        assert res.status_code == 201

    # Custom Merge Sort via DSA package
    sorted_res = await client.get(
        "/api/v1/students?dsa_sort=merge&sort_by=full_name&sort_order=asc",
        headers=hdrs,
    )
    assert sorted_res.status_code == 200
    body = sorted_res.json()
    assert [s["full_name"] for s in body["items"]] == ["Aarav Patel", "Zara Khan"]
    assert body["metrics"]["algorithm"] == "merge_sort"

    # HashTable lookup
    lookup = await client.get(
        "/api/v1/students/lookup?q=STD-2026-0001&method=hash",
        headers=hdrs,
    )
    assert lookup.status_code == 200
    assert lookup.json()["student"]["full_name"] == "Zara Khan"

    # Update + Stack Undo
    sid = lookup.json()["student"]["id"]
    upd = await client.patch(
        f"/api/v1/students/{sid}",
        json={"full_name": "Zara Modified"},
        headers=hdrs,
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Zara Modified"

    undo = await client.post("/api/v1/students/undo", headers=hdrs)
    assert undo.status_code == 200
    assert undo.json()["full_name"] == "Zara Khan"

    # Soft Delete + Restore
    del_res = await client.delete(f"/api/v1/students/{sid}", headers=hdrs)
    assert del_res.status_code == 200
    assert del_res.json()["is_deleted"] is True

    rest_res = await client.post(f"/api/v1/students/{sid}/restore", headers=hdrs)
    assert rest_res.status_code == 200
    assert rest_res.json()["is_deleted"] is False
