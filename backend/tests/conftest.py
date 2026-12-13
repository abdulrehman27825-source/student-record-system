from collections.abc import AsyncGenerator
from datetime import date
import uuid

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.core.security import create_access_token, hash_password
from backend.app.database import Base, get_db
from backend.app.main import app
from backend.app.models import Department, Role, User


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def seeded_env(db_session: AsyncSession) -> dict[str, object]:
    roles = {}
    for r_name in ("super_admin", "admin", "teacher", "viewer"):
        role = Role(id=uuid.uuid4(), name=r_name, description=r_name)
        db_session.add(role)
        roles[r_name] = role

    cs_dept = Department(id=uuid.uuid4(), code="CS", name="Computer Science")
    ee_dept = Department(id=uuid.uuid4(), code="EE", name="Electrical Engineering")
    db_session.add_all([cs_dept, ee_dept])
    await db_session.flush()

    super_admin = User(
        id=uuid.uuid4(),
        role_id=roles["super_admin"].id,
        email="super@srms.test",
        full_name="Super Admin",
        password_hash=hash_password("SuperPass123!"),
        is_active=True,
    )
    admin = User(
        id=uuid.uuid4(),
        role_id=roles["admin"].id,
        email="admin@srms.test",
        full_name="Admin User",
        password_hash=hash_password("AdminPass123!"),
        is_active=True,
    )
    teacher = User(
        id=uuid.uuid4(),
        role_id=roles["teacher"].id,
        email="teacher@srms.test",
        full_name="CS Teacher",
        password_hash=hash_password("TeacherPass123!"),
        is_active=True,
        departments=[cs_dept],
    )
    viewer = User(
        id=uuid.uuid4(),
        role_id=roles["viewer"].id,
        email="viewer@srms.test",
        full_name="Read Only Viewer",
        password_hash=hash_password("ViewerPass123!"),
        is_active=True,
    )
    db_session.add_all([super_admin, admin, teacher, viewer])
    await db_session.commit()

    return {
        "super_admin": super_admin,
        "admin": admin,
        "teacher": teacher,
        "viewer": viewer,
        "cs_dept": cs_dept,
        "ee_dept": ee_dept,
        "today": date.today().isoformat(),
    }


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


def auth_headers(user: User, role_name: str) -> dict[str, str]:
    token = create_access_token(str(user.id), role_name)
    return {"Authorization": f"Bearer {token}"}
