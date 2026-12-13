from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from backend.app.config import get_settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base SQLAlchemy ORM declarative class with consistent naming conventions."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def normalize_async_database_url(url: str) -> str:
    """Ensure PostgreSQL URLs use asyncpg driver."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://") and "+" not in url.split("://")[0]:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


def build_engine(database_url: str | None = None) -> AsyncEngine:
    """Create a serverless-safe async SQLAlchemy engine compatible with Supabase pgbouncer."""
    settings = get_settings()
    raw_url = database_url or settings.database_url
    async_url = normalize_async_database_url(raw_url)

    connect_args: dict[str, Any] = {}
    engine_kwargs: dict[str, Any] = {
        "echo": False,
        "future": True,
    }

    if async_url.startswith("postgresql+asyncpg://"):
        # Critical for Supabase Transaction Pooler (pgbouncer):
        # 1) NullPool prevents holding idle connections across serverless invocations.
        # 2) statement_cache_size=0 disables prepared statement caching.
        connect_args = {
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
        }
        engine_kwargs["poolclass"] = NullPool
    elif async_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}

    return create_async_engine(async_url, connect_args=connect_args, **engine_kwargs)


engine = build_engine()
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency providing a scoped async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
