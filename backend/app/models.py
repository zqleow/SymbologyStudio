"""Database model.

One table holds every configuration. The parts the API filters on (owner,
visibility, dataset, default flag) are real columns with constraints and
indexes; the display settings themselves are a JSON document (``body``) because
they are always read and written whole and their shape is versioned separately
(``schema_version``, see ``app/schema_versions.py``).
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Dialect,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    TypeDecorator,
    Uuid,
    false,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Visibility(StrEnum):
    PRIVATE = "private"  # owner only
    UNLISTED = "unlisted"  # anyone holding the share link
    PUBLIC = "public"  # listed for every user


class UTCDateTime(TypeDecorator[datetime]):
    """Timezone-aware UTC datetimes on both databases.

    PostgreSQL keeps the timezone; SQLite stores text and returns naive values,
    so the UTC timezone is re-attached on the way out.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("Naive datetimes are not allowed; use UTC.")
        return value.astimezone(UTC) if value is not None else None

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


def utcnow() -> datetime:
    return datetime.now(UTC)


# JSONB on PostgreSQL (binary, indexable), JSON text on SQLite.
JSONDocument = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    # Deterministic constraint names, identical on SQLite and PostgreSQL, so
    # migrations can refer to them and the drift test can compare them.
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        }
    )


class ConfigurationRecord(Base):
    __tablename__ = "configurations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500))
    # NULL for system configurations such as the seeded default.
    owner_id: Mapped[str | None] = mapped_column(String(64), index=True)
    visibility: Mapped[str] = mapped_column(String(16), default=Visibility.PRIVATE)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # Random, unguessable token used in share links. Set when first published.
    share_slug: Mapped[str | None] = mapped_column(String(32), unique=True)
    schema_version: Mapped[int] = mapped_column(Integer)
    body: Mapped[dict[str, Any]] = mapped_column(JSONDocument)
    # Provenance: the configuration this one was copied from, if any.
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("configurations.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    __table_args__ = (
        CheckConstraint(
            "visibility IN ('private', 'unlisted', 'public')",
            name="visibility",
        ),
        CheckConstraint(
            "NOT is_default OR visibility = 'public'",
            name="default_is_public",
        ),
        # At most one default per dataset, enforced by the database itself.
        # Both SQLite and PostgreSQL support partial unique indexes.
        Index(
            "uq_configurations_default_per_dataset",
            "dataset_id",
            unique=True,
            sqlite_where=text("is_default = 1"),
            postgresql_where=text("is_default"),
        ),
        Index("ix_configurations_dataset_visibility", "dataset_id", "visibility"),
    )
