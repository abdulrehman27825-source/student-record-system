from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from backend.app.schemas.department import DepartmentOut


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    role_name: str = Field(..., pattern="^(super_admin|admin|teacher|viewer)$")
    department_ids: list[uuid.UUID] = Field(default_factory=list)
    is_active: bool = True


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    role_name: str | None = Field(default=None, pattern="^(super_admin|admin|teacher|viewer)$")
    department_ids: list[uuid.UUID] | None = None
    is_active: bool | None = None
    unlock_account: bool = False


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role_name: str
    is_active: bool
    failed_login_attempts: int
    locked_until: datetime | None = None
    last_login_at: datetime | None = None
    departments: list[DepartmentOut]
    created_at: datetime
    updated_at: datetime
