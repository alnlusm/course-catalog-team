"""lessons, progress and course constraints

Revision ID: 0004
Revises: 0003
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COURSE_CHECKS = {
    "courses_id_check": "id ~ '^[a-z0-9]+(-[a-z0-9]+)*$' AND length(id) <= 64",
    "courses_title_check": "length(title) BETWEEN 3 AND 120",
    "courses_description_check": "length(description) <= 2000",
    "courses_level_check": "level IN ('beginner', 'intermediate', 'advanced')",
}


def upgrade() -> None:
    for name, condition in COURSE_CHECKS.items():
        op.create_check_constraint(name, "courses", condition)
    op.create_index("courses_is_elective_idx", "courses", ["is_elective"])
    op.create_index("courses_level_idx", "courses", ["level"])
    op.create_index("courses_likes_idx", "courses", ["likes"])
    op.create_table(
        "lessons",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("course_id", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("is_preview", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("video_key", sa.Text(), nullable=True),
        sa.Column("video_type", sa.Text(), nullable=True),
        sa.Column("video_size", sa.BigInteger(), nullable=True),
        sa.CheckConstraint("video_type IN ('mp4', 'webm')", name="lessons_video_type_check"),
        sa.CheckConstraint(
            "(video_key IS NULL AND video_type IS NULL AND video_size IS NULL)"
            " OR (video_key IS NOT NULL AND video_type IS NOT NULL"
            " AND video_size IS NOT NULL)",
            name="lessons_video_check",
        ),
        sa.CheckConstraint("duration_seconds BETWEEN 1 AND 21600", name="lessons_duration_seconds_check"),
        sa.CheckConstraint("length(description) <= 2000", name="lessons_description_check"),
        sa.CheckConstraint("length(title) BETWEEN 3 AND 120", name="lessons_title_check"),
        sa.CheckConstraint("position >= 1", name="lessons_position_check"),
        sa.CheckConstraint("video_size > 0", name="lessons_video_size_check"),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], name="lessons_course_id_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="lessons_pkey"),
    )
    op.create_index("lessons_course_id_position_idx", "lessons", ["course_id", "position"])
    op.create_table(
        "lesson_progress",
        sa.Column("student_id", sa.BigInteger(), nullable=False),
        sa.Column("lesson_id", sa.BigInteger(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], name="lesson_progress_lesson_id_fkey", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], name="lesson_progress_student_id_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("student_id", "lesson_id", name="lesson_progress_pkey"),
    )
    op.create_index("lesson_progress_lesson_id_idx", "lesson_progress", ["lesson_id"])


def downgrade() -> None:
    op.drop_table("lesson_progress")
    op.drop_table("lessons")
    op.drop_index("courses_likes_idx", table_name="courses")
    op.drop_index("courses_level_idx", table_name="courses")
    op.drop_index("courses_is_elective_idx", table_name="courses")
    for name in COURSE_CHECKS:
        op.drop_constraint(name, "courses", type_="check")
