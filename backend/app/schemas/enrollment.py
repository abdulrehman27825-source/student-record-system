from datetime import datetime
from decimal import Decimal
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.course import CourseSummaryOut


class EnrollmentCreate(BaseModel):
    student_id: uuid.UUID
    course_id: uuid.UUID
    semester: int = Field(..., ge=1, le=8)
    academic_term: str = Field(..., min_length=3, max_length=32)


class EnrollmentStatusUpdate(BaseModel):
    status: Literal["Enrolled", "Completed", "Dropped"]


class MarkUpsert(BaseModel):
    midterm_marks: Decimal = Field(..., ge=Decimal("0"), le=Decimal("30"))
    sessional_marks: Decimal = Field(..., ge=Decimal("0"), le=Decimal("20"))
    final_marks: Decimal = Field(..., ge=Decimal("0"), le=Decimal("50"))


class MarkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    enrollment_id: uuid.UUID
    midterm_marks: Decimal
    sessional_marks: Decimal
    final_marks: Decimal
    total_marks: Decimal
    grade_letter: str
    grade_points: Decimal
    graded_at: datetime
    updated_at: datetime


class EnrollmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    student_code: str
    student_name: str
    department_code: str
    course_id: uuid.UUID
    course: CourseSummaryOut
    semester: int
    academic_term: str
    status: str
    enrolled_at: datetime
    mark: MarkOut | None = None


class SemesterGpaSummary(BaseModel):
    semester: int
    total_credits: int
    semester_gpa: Decimal
    courses_count: int


class StudentTranscriptOut(BaseModel):
    student_id: uuid.UUID
    student_code: str
    full_name: str
    cgpa: Decimal
    semesters: list[SemesterGpaSummary]
    enrollments: list[EnrollmentOut]
