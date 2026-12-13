"""Create the configurations table.

Revision ID: 0001
Revises:
Create Date: 2026-12-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.models import UTCDateTime

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "configurations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dataset_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("owner_id", sa.String(length=64), nullable=True),
        sa.Column("visibility", sa.String(length=16), nullable=False),
        sa.Column("is_default", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("share_slug", sa.String(length=32), nullable=True),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column(
            "body",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.Column("published_at", UTCDateTime(), nullable=True),
        sa.CheckConstraint(
            "visibility IN ('private', 'unlisted', 'public')",
            name=op.f("ck_configurations_visibility"),
        ),
        sa.CheckConstraint(
            "NOT is_default OR visibility = 'public'",
            name=op.f("ck_configurations_default_is_public"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["configurations.id"],
            name=op.f("fk_configurations_source_id"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_configurations")),
        sa.UniqueConstraint("share_slug", name=op.f("uq_configurations_share_slug")),
    )
    op.create_index(op.f("ix_configurations_owner_id"), "configurations", ["owner_id"])
    op.create_index(
        op.f("ix_configurations_dataset_visibility"), "configurations", ["dataset_id", "visibility"]
    )
    op.create_index(
        op.f("uq_configurations_default_per_dataset"),
        "configurations",
        ["dataset_id"],
        unique=True,
        sqlite_where=sa.text("is_default = 1"),
        postgresql_where=sa.text("is_default"),
    )


def downgrade() -> None:
    op.drop_index(op.f("uq_configurations_default_per_dataset"), table_name="configurations")
    op.drop_index(op.f("ix_configurations_dataset_visibility"), table_name="configurations")
    op.drop_index(op.f("ix_configurations_owner_id"), table_name="configurations")
    op.drop_table("configurations")
