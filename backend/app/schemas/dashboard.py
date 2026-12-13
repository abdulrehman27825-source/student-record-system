from datetime import datetime
from decimal import Decimal
import uuid

from pydantic import BaseModel


class DashboardKpiCards(BaseModel):
    total_students: int
    active_students: int
    inactive_students: int
    total_departments: int
    total_enrollments: int
    average_marks: float
    average_cgpa: float


class TopPerformerOut(BaseModel):
    id: uuid.UUID
    student_code: str
    full_name: str
    department_code: str
    semester: int
    cgpa: Decimal


class TrendPointOut(BaseModel):
    period: str
    registrations: int
    enrollments: int


class DepartmentStatOut(BaseModel):
    department_code: str
    department_name: str
    student_count: int
    average_cgpa: float


class SemesterStatOut(BaseModel):
    semester: str
    student_count: int
    average_cgpa: float


class GradeDistributionOut(BaseModel):
    grade: str
    count: int


class RecentStudentOut(BaseModel):
    id: uuid.UUID
    student_code: str
    full_name: str
    department_code: str
    status: str
    cgpa: Decimal
    created_at: datetime
    updated_at: datetime


class RecentActivityOut(BaseModel):
    id: uuid.UUID
    actor_name: str | None
    action: str
    entity: str
    entity_id: str | None
    ip_address: str | None
    created_at: datetime


class DashboardResponse(BaseModel):
    cards: DashboardKpiCards
    top_performers: list[TopPerformerOut]
    top_performers_algorithm: str
    enrollment_trend: list[TrendPointOut]
    department_stats: list[DepartmentStatOut]
    semester_stats: list[SemesterStatOut]
    grade_distribution: list[GradeDistributionOut]
    recent_registrations: list[RecentStudentOut]
    recent_updates: list[RecentStudentOut]
    recent_activity: list[RecentActivityOut]
