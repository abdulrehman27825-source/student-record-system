import pytest
from httpx import AsyncClient

from backend.app.models import User
from backend.tests.conftest import auth_headers


@pytest.mark.asyncio
async def test_dashboard_and_dsa_lab_endpoints(client: AsyncClient, seeded_env: dict) -> None:
    admin: User = seeded_env["admin"]
    cs_dept = seeded_env["cs_dept"]
    hdrs = auth_headers(admin, "admin")

    for i in range(4):
        await client.post(
            "/api/v1/students",
            json={
                "student_code": f"STD-DL-0{i}",
                "registration_number": f"2026-CS-80{i}",
                "full_name": f"Student {i}",
                "father_name": "Parent",
                "email": f"dl{i}@srms.test",
                "phone": f"+92-300-888000{i}",
                "department_id": str(cs_dept.id),
                "semester": (i % 4) + 1,
                "section": "A",
                "date_of_birth": "2005-03-03",
                "address": "Campus",
                "enrollment_date": "2026-09-01",
                "status": "Active",
            },
            headers=hdrs,
        )

    dash = await client.get("/api/v1/dashboard", headers=hdrs)
    assert dash.status_code == 200
    assert dash.json()["cards"]["total_students"] == 4
    assert "MaxHeap" in dash.json()["top_performers_algorithm"]

    sort_lab = await client.post(
        "/api/v1/dsa-lab/sort",
        json={"algorithm": "quick", "sort_by": "student_code", "ascending": True, "dataset_size": 10},
        headers=hdrs,
    )
    assert sort_lab.status_code == 200
    assert len(sort_lab.json()["result_items"]) == 4

    bench = await client.get("/api/v1/dsa-lab/benchmark?sort_by=cgpa", headers=hdrs)
    assert bench.status_code == 200
    assert len(bench.json()["entries"]) > 0
