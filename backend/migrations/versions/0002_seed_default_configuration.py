"""Seed the default configuration for the Landscape Trees dataset.

Seeding in a migration (not app startup code) means every environment gets
exactly the same default, at a known version, on both SQLite and PostgreSQL.
To change the default later, add a new migration rather than editing this one.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-13
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

from app.models import UTCDateTime

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")

# Ranges chosen from the data: Height runs 1-132 ft (mean ~40),
# C_Storage runs 0-13,228 lb (mean ~870, heavily skewed, so stops are
# concentrated at the low end).
DEFAULT_BODY = {
    "symbolConfig": {
        "size": {
            "field": "Height",
            "stops": [{"value": 0, "size": 3}, {"value": 100, "size": 16}],
        },
        "color": {
            "field": "C_Storage",
            "stops": [
                {"value": 0, "color": "#f7fcb9"},
                {"value": 1000, "color": "#78c679"},
                {"value": 4000, "color": "#006837"},
            ],
        },
    },
    "tableConfig": {
        "columns": [
            "Tree_ID",
            "Cmn_Name",
            "Sci_Name",
            "Condition",
            "Height",
            "C_Storage",
            "Native",
            "Land_Use",
        ]
    },
}

configurations = sa.table(
    "configurations",
    sa.column("id", sa.Uuid()),
    sa.column("dataset_id", sa.String()),
    sa.column("name", sa.String()),
    sa.column("description", sa.String()),
    sa.column("owner_id", sa.String()),
    sa.column("visibility", sa.String()),
    sa.column("is_default", sa.Boolean()),
    sa.column("share_slug", sa.String()),
    sa.column("schema_version", sa.Integer()),
    sa.column("body", sa.JSON()),
    sa.column("created_at", UTCDateTime()),
    sa.column("published_at", UTCDateTime()),
)


def upgrade() -> None:
    seeded_at = datetime(2026, 12, 13, tzinfo=UTC)
    op.bulk_insert(
        configurations,
        [
            {
                "id": DEFAULT_ID,
                "dataset_id": "landscape-trees",
                "name": "Standard: height and carbon storage",
                "description": "Point size shows tree height; colour shows stored carbon. "
                "The table lists identification, condition and key measurements.",
                "owner_id": None,
                "visibility": "public",
                "is_default": True,
                "share_slug": "default",
                "schema_version": 1,
                "body": DEFAULT_BODY,
                "created_at": seeded_at,
                "published_at": seeded_at,
            }
        ],
    )


def downgrade() -> None:
    op.execute(configurations.delete().where(configurations.c.id == DEFAULT_ID))
