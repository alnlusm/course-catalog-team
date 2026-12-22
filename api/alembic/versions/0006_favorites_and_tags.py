"""favorites and tags

Revision ID: 0006
Revises: 0005
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

def upgrade() -> None:
    op.create_table(
        "favorites",
        sa.Column("student_id", sa.BigInteger(), nullable=False),
        sa.Column("course_id", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], name="favorites_course_id_fkey", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], name="favorites_student_id_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("student_id", "course_id", name="favorites_pkey"),
    )
    op.create_index("favorites_course_id_idx", "favorites", ["course_id"])
    op.create_table(
        "tags",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.CheckConstraint("name ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="tags_name_format_check"),
        sa.CheckConstraint("length(name) BETWEEN 2 AND 30", name="tags_name_length_check"),
        sa.PrimaryKeyConstraint("id", name="tags_pkey"),
        sa.UniqueConstraint("name", name="tags_name_key"),
    )
    op.create_table(
        "course_tags",
        sa.Column("course_id", sa.Text(), nullable=False),
        sa.Column("tag_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], name="course_tags_course_id_fkey", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], name="course_tags_tag_id_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("course_id", "tag_id", name="course_tags_pkey"),
    )
    op.create_index("course_tags_tag_id_idx", "course_tags", ["tag_id"])


def downgrade() -> None:
    op.drop_table("course_tags")
    op.drop_table("tags")
    op.drop_table("favorites")
