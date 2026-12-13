from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_name: str = "Student Record Management System (SRMS)"
    api_v1_prefix: str = "/api/v1"
    frontend_url: str = "http://localhost:3000"
    cors_origins: str = "http://localhost:3000"

    # Database (Supabase Transaction Pooler for runtime, Direct URL for migrations)
    database_url: str = "sqlite+aiosqlite:///./srms_dev.db"
    direct_url: str = "sqlite:///./srms_dev.db"

    # JWT & Cookie Security
    jwt_secret_key: str = "dev-only-insecure-secret-change-in-production-32chars"
    jwt_refresh_secret_key: str = "dev-only-insecure-refresh-secret-change-in-prod"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str | None = None

    # Auth Hardening
    max_failed_login_attempts: int = 5
    account_lockout_minutes: int = 15
    login_rate_limit_attempts: int = 10
    login_rate_limit_window_seconds: int = 60

    # Supabase Storage
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "student-avatars"

    # Email / Password Reset
    email_provider: Literal["resend", "smtp", "console"] = "console"
    resend_api_key: str = ""
    email_from: str = "SRMS Academic Portal <noreply@example.com>"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    password_reset_expire_minutes: int = 30

    # Seed defaults (must be overridden in env for real environments)
    super_admin_email: str = ""
    super_admin_name: str = "System Super Admin"
    super_admin_password: str = ""
    seed_demo_data: bool = True

    @field_validator("cors_origins")
    @classmethod
    def normalize_cors(cls, value: str) -> str:
        return ",".join(origin.strip() for origin in value.split(",") if origin.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        return [o for o in self.cors_origins.split(",") if o]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
