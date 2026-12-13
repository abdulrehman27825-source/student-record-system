import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base


class CoursePrerequisite(Base):
    """Directed edge (course -> prerequisite) used by the Graph DSA module."""

    __tablename__ = "course_prerequisites"
    __table_args__ = (
        CheckConstraint(
            "course_id <> prerequisite_course_id",
            name="no_self_prerequisite",
        ),
    )

    course_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True
    )
    prerequisite_course_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True
    )


class Course(Base):
    """Academic course belonging to a department and semester."""

    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("credit_hours >= 1 AND credit_hours <= 6", name="credit_hours_range"),
        CheckConstraint("semester >= 1 AND semester <= 8", name="course_semester_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    course_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    credit_hours: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    semester: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    department: Mapped["Department"] = relationship(
        "Department", back_populates="courses", lazy="selectin"
    )
    enrollments: Mapped[list["Enrollment"]] = relationship("Enrollment", back_populates="course")
    prerequisites: Mapped[list["Course"]] = relationship(
        "Course",
        secondary="course_prerequisites",
        primaryjoin=id == CoursePrerequisite.course_id,
        secondaryjoin=id == CoursePrerequisite.prerequisite_course_id,
        lazy="selectin",
    )
