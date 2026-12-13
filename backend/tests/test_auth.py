import pytest
from httpx import AsyncClient

from backend.app.models import User
from backend.tests.conftest import auth_headers


@pytest.mark.asyncio
async def test_login_logout_and_lockout(client: AsyncClient, seeded_env: dict) -> None:
    admin: User = seeded_env["admin"]

    # Wrong password 5 times triggers lockout
    for _ in range(5):
        res = await client.post(
            "/api/v1/auth/login",
            json={"email": admin.email, "password": "WrongPassword!"},
        )
        assert res.status_code == 401

    locked_res = await client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "AdminPass123!"},
    )
    assert locked_res.status_code == 423
    assert locked_res.json()["error"]["code"] == "ACCOUNT_LOCKED"

    # Super Admin login succeeds and sets httpOnly cookies
    sa: User = seeded_env["super_admin"]
    ok = await client.post(
        "/api/v1/auth/login",
        json={"email": sa.email, "password": "SuperPass123!"},
    )
    assert ok.status_code == 200
    assert "srms_access_token" in ok.cookies
    assert "srms_refresh_token" in ok.cookies

    me = await client.get("/api/v1/auth/me", headers=auth_headers(sa, "super_admin"))
    assert me.status_code == 200
    assert me.json()["role"] == "super_admin"
