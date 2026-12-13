from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from backend.app.schemas.department import DepartmentOut


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class AuthenticatedUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    permissions: list[str]
    departments: list[DepartmentOut]
    last_login_at: datetime | None = None


class AuthSessionResponse(BaseModel):
    user: AuthenticatedUserOut
    message: str = "Authenticated"
