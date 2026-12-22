from datetime import datetime

from sqlalchemy import (
    REAL,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Index,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("credits > 0", name="credits"),
        CheckConstraint("likes >= 0", name="likes"),
        CheckConstraint(
            "id ~ '^[a-z0-9]+(-[a-z0-9]+)*$' AND length(id) <= 64", name="id"
        ),
        CheckConstraint("length(title) BETWEEN 3 AND 120", name="title"),
        CheckConstraint("length(description) <= 2000", name="description"),
        CheckConstraint(
            "level IN ('beginner', 'intermediate', 'advanced')", name="level"
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    description: Mapped[str]
    credits: Mapped[int]
    is_elective: Mapped[bool] = mapped_column(
        server_default=text("false"), index=True
    )
    likes: Mapped[int] = mapped_column(server_default=text("0"), index=True)
    level: Mapped[str] = mapped_column(index=True)

    enrollments: Mapped[list["Enrollment"]] = relationship(
        back_populates="course", passive_deletes=True
    )


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (CheckConstraint("length(name) >= 2", name="name"),)

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)

    enrollments: Mapped[list["Enrollment"]] = relationship(
        back_populates="student", passive_deletes=True
    )


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("course_id", "student_id"),)

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT")
    )
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("students.id", ondelete="CASCADE"), index=True
    )
    enrolled_at: Mapped[datetime] = mapped_column(server_default=func.now())

    course: Mapped["Course"] = relationship(back_populates="enrollments")
    student: Mapped["Student"] = relationship(back_populates="enrollments")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('student', 'admin')", name="role"),)

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(server_default=text("'student'"))
    student_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("students.id", ondelete="SET NULL"), unique=True
    )

    student: Mapped[Student | None] = relationship()


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (
        CheckConstraint("position >= 1", name="position"),
        CheckConstraint("length(title) BETWEEN 3 AND 120", name="title"),
        CheckConstraint("length(description) <= 2000", name="description"),
        CheckConstraint(
            "duration_seconds BETWEEN 1 AND 21600", name="duration_seconds"
        ),
        CheckConstraint("video_type IN ('mp4', 'webm')", name="video_type"),
        CheckConstraint("video_size > 0", name="video_size"),
        CheckConstraint(
            "(video_key IS NULL AND video_type IS NULL AND video_size IS NULL)"
            " OR (video_key IS NOT NULL AND video_type IS NOT NULL"
            " AND video_size IS NOT NULL)",
            name="video",
        ),
        Index("lessons_course_id_position_idx", "course_id", "position"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE")
    )
    position: Mapped[int]
    title: Mapped[str]
    description: Mapped[str] = mapped_column(server_default=text("''"))
    duration_seconds: Mapped[int]
    is_preview: Mapped[bool] = mapped_column(server_default=text("false"))
    video_key: Mapped[str | None]
    video_type: Mapped[str | None]
    video_size: Mapped[int | None] = mapped_column(BigInteger)


class LessonProgress(Base):
    __tablename__ = "lesson_progress"

    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("students.id", ondelete="CASCADE"), primary_key=True
    )
    lesson_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("lessons.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    completed_at: Mapped[datetime] = mapped_column(server_default=func.now())


class CourseEmbedding(Base):
    __tablename__ = "course_embeddings"

    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True
    )
    model: Mapped[str]
    content_hash: Mapped[str]
    embedding: Mapped[list[float]] = mapped_column(ARRAY(REAL))
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Favorite(Base):
    __tablename__ = "favorites"

    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("students.id", ondelete="CASCADE"), primary_key=True
    )
    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (
        CheckConstraint("name ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="name_format"),
        CheckConstraint("length(name) BETWEEN 2 AND 30", name="name_length"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    name: Mapped[str] = mapped_column(unique=True)


class CourseTag(Base):
    __tablename__ = "course_tags"

    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True
    )
    tag_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True,
        index=True,
    )
