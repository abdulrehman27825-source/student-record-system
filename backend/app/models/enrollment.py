import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base


class Enrollment(Base):
    """Student course enrollment per academic term."""

    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "course_id",
            "academic_term",
            name="uq_student_course_term",
        ),
        CheckConstraint("semester >= 1 AND semester <= 8", name="enrollment_semester_range"),
        CheckConstraint(
            "status IN ('Enrolled', 'Completed', 'Dropped')",
            name="valid_enrollment_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    semester: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    academic_term: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Enrolled")
    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    student: Mapped["Student"] = relationship("Student", back_populates="enrollments")
    course: Mapped["Course"] = relationship(
        "Course", back_populates="enrollments", lazy="selectin"
    )
    mark: Mapped["Mark | None"] = relationship(
        "Mark", back_populates="enrollment", uselist=False, cascade="all, delete-orphan", lazy="selectin"
    )


class Mark(Base):
    """Marks and computed GPA grade points for an enrollment."""

    __tablename__ = "marks"
    __table_args__ = (
        CheckConstraint("midterm_marks >= 0 AND midterm_marks <= 30", name="midterm_range"),
        CheckConstraint("sessional_marks >= 0 AND sessional_marks <= 20", name="sessional_range"),
        CheckConstraint("final_marks >= 0 AND final_marks <= 50", name="final_range"),
        CheckConstraint("total_marks >= 0 AND total_marks <= 100", name="total_range"),
        CheckConstraint("grade_points >= 0.00 AND grade_points <= 4.00", name="gpa_points_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("enrollments.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    midterm_marks: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("0.00")
    )
    sessional_marks: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("0.00")
    )
    final_marks: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("0.00")
    )
    total_marks: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    grade_letter: Mapped[str] = mapped_column(String(2), nullable=False)
    grade_points: Mapped[Decimal] = mapped_column(Numeric(3, 2), nullable=False)
    graded_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    graded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    enrollment: Mapped["Enrollment"] = relationship("Enrollment", back_populates="mark")
