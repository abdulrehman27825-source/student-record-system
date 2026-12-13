from datetime import datetime, timedelta, timezone

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import get_settings
from backend.app.exceptions import AppException
from backend.app.models.password_reset import AuthRateLimit


async def enforce_rate_limit(
    db: AsyncSession,
    rate_key: str,
    max_attempts: int | None = None,
    window_seconds: int | None = None,
) -> None:
    """Serverless-safe sliding/fixed window rate limiter persisted in PostgreSQL."""
    settings = get_settings()
    limit = max_attempts or settings.login_rate_limit_attempts
    window = window_seconds or settings.login_rate_limit_window_seconds
    now = datetime.now(timezone.utc)

    record = (
        await db.execute(select(AuthRateLimit).where(AuthRateLimit.rate_key == rate_key))
    ).scalar_one_or_none()

    if record is None:
        db.add(AuthRateLimit(rate_key=rate_key, attempt_count=1, window_start=now))
        await db.commit()
        return

    window_start = record.window_start
    if window_start.tzinfo is None:
        window_start = window_start.replace(tzinfo=timezone.utc)

    if now - window_start >= timedelta(seconds=window):
        record.attempt_count = 1
        record.window_start = now
        await db.commit()
        return

    if record.attempt_count >= limit:
        retry_after = int((window_start + timedelta(seconds=window) - now).total_seconds())
        raise AppException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMIT_EXCEEDED",
            message=f"Too many attempts. Please try again in {max(1, retry_after)} seconds.",
            details={"retry_after_seconds": max(1, retry_after)},
        )

    record.attempt_count += 1
    await db.commit()


async def reset_rate_limit(db: AsyncSession, rate_key: str) -> None:
    """Clear rate limit bucket on successful login."""
    record = (
        await db.execute(select(AuthRateLimit).where(AuthRateLimit.rate_key == rate_key))
    ).scalar_one_or_none()
    if record is not None:
        await db.delete(record)
        await db.commit()
