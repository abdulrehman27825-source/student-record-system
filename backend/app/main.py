from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import get_settings
from backend.app.exceptions import register_exception_handlers
from backend.app.routers import (
    audit_logs,
    auth,
    courses,
    dashboard,
    departments,
    dsa_lab,
    enrollments,
    health,
    students,
    users,
)

settings = get_settings()


def create_app() -> FastAPI:
    """Create and configure the SRMS FastAPI application."""
    docs_url = None if settings.is_production else "/api/docs"
    redoc_url = None if settings.is_production else "/api/redoc"
    openapi_url = None if settings.is_production else "/api/openapi.json"

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
    )

    register_exception_handlers(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response

    prefix = settings.api_v1_prefix
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(users.router, prefix=prefix)
    app.include_router(departments.router, prefix=prefix)
    app.include_router(audit_logs.router, prefix=prefix)
    app.include_router(students.router, prefix=prefix)
    app.include_router(courses.router, prefix=prefix)
    app.include_router(enrollments.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)
    app.include_router(dsa_lab.router, prefix=prefix)
    return app


app = create_app()
