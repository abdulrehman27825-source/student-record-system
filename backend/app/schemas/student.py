from datetime import date, datetime
from decimal import Decimal
import re
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from backend.app.schemas.department import DepartmentOut

PHONE_PATTERN = re.compile(r"^\+?[0-9\-\s]{7,20}$")
STUDENT_STATUSES = ("Active", "Inactive", "Graduated", "Suspended")


class StudentBase(BaseModel):
    student_code: str = Field(..., min_length=3, max_length=32)
    registration_number: str = Field(..., min_length=3, max_length=40)
    full_name: str = Field(..., min_length=2, max_length=150)
    father_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    phone: str = Field(..., min_length=7, max_length=24)
    department_id: uuid.UUID
    semester: int = Field(..., ge=1, le=8)
    section: str = Field(..., min_length=1, max_length=10)
    date_of_birth: date
    gender: str | None = Field(default=None, max_length=20)
    address: str = Field(..., min_length=3, max_length=500)
    enrollment_date: date
    status: Literal["Active", "Inactive", "Graduated", "Suspended"] = "Active"

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        cleaned = value.strip()
        if not PHONE_PATTERN.match(cleaned):
            raise ValueError("Phone number must contain 7-20 digits, spaces, hyphens, or leading '+'.")
        return cleaned


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    student_code: str | None = Field(default=None, min_length=3, max_length=32)
    registration_number: str | None = Field(default=None, min_length=3, max_length=40)
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    father_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=24)
    department_id: uuid.UUID | None = None
    semester: int | None = Field(default=None, ge=1, le=8)
    section: str | None = Field(default=None, min_length=1, max_length=10)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    address: str | None = Field(default=None, min_length=3, max_length=500)
    enrollment_date: date | None = None
    status: Literal["Active", "Inactive", "Graduated", "Suspended"] | None = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not PHONE_PATTERN.match(cleaned):
            raise ValueError("Phone number must contain 7-20 digits, spaces, hyphens, or leading '+'.")
        return cleaned


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_code: str
    registration_number: str
    full_name: str
    father_name: str
    email: EmailStr
    phone: str
    department_id: uuid.UUID
    department: DepartmentOut
    semester: int
    section: str
    date_of_birth: date
    gender: str | None = None
    address: str
    enrollment_date: date
    status: str
    profile_image_url: str | None = None
    cgpa: Decimal
    is_deleted: bool
    deleted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class DsaMetricsOut(BaseModel):
    algorithm: str
    comparisons: int
    swaps: int
    steps: int
    execution_time_ms: float
    input_size: int


class StudentDsaQueryResponse(BaseModel):
    items: list[StudentOut]
    total: int
    page: int
    page_size: int
    total_pages: int
    metrics: DsaMetricsOut | None = None


class StudentLookupResponse(BaseModel):
    student: StudentOut | None = None
    metrics: DsaMetricsOut


class CsvRowError(BaseModel):
    row_number: int
    student_code: str | None = None
    error: str


class StudentCsvImportReport(BaseModel):
    total_rows: int
    imported_count: int
    failed_count: int
    errors: list[CsvRowError]


class UndoActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    entity: str
    entity_id: uuid.UUID
    action_type: str
    created_at: datetime


class ImportJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_type: str
    status: str
    result_summary: dict[str, Any] | None = None
    created_at: datetime
    processed_at: datetime | None = None
