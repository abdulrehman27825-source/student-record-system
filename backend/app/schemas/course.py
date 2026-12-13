from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.department import DepartmentOut


class CourseSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    course_code: str
    title: str
    credit_hours: int
    semester: int


class CourseCreate(BaseModel):
    course_code: str = Field(..., min_length=3, max_length=24)
    title: str = Field(..., min_length=2, max_length=160)
    credit_hours: int = Field(..., ge=1, le=6)
    department_id: uuid.UUID
    semester: int = Field(..., ge=1, le=8)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool = True
    prerequisite_ids: list[uuid.UUID] = Field(default_factory=list)


class CourseUpdate(BaseModel):
    course_code: str | None = Field(default=None, min_length=3, max_length=24)
    title: str | None = Field(default=None, min_length=2, max_length=160)
    credit_hours: int | None = Field(default=None, ge=1, le=6)
    department_id: uuid.UUID | None = None
    semester: int | None = Field(default=None, ge=1, le=8)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None
    prerequisite_ids: list[uuid.UUID] | None = None


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    course_code: str
    title: str
    credit_hours: int
    department_id: uuid.UUID
    department: DepartmentOut
    semester: int
    description: str | None = None
    is_active: bool
    prerequisites: list[CourseSummaryOut]
    created_at: datetime
    updated_at: datetime


class GraphNodeOut(BaseModel):
    id: str
    course_code: str
    title: str
    semester: int


class GraphEdgeOut(BaseModel):
    source: str
    target: str


class CourseGraphResponse(BaseModel):
    nodes: list[GraphNodeOut]
    edges: list[GraphEdgeOut]
    topological_order: list[str]
    has_cycle: bool
