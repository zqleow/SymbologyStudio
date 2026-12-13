"""Database-level guarantees and schema evolution, on whichever database is under test."""

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Base, ConfigurationRecord, Visibility
from app.schema_versions import UnsupportedSchemaVersion, upgrade_document

BODY = {"symbolConfig": {}, "tableConfig": {"columns": ["Height"]}}


def test_migrations_match_models(client: TestClient, database_url: str) -> None:
    """Fails if someone changes app/models.py without writing a migration."""
    engine = create_engine(database_url)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()
    assert diff == []


def test_only_one_default_per_dataset(client: TestClient, database_url: str) -> None:
    engine = create_engine(database_url)
    with Session(engine) as session:
        session.add(
            ConfigurationRecord(
                dataset_id="landscape-trees",
                name="Second default",
                visibility=Visibility.PUBLIC,
                is_default=True,
                schema_version=1,
                body=BODY,
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
    engine.dispose()


def test_default_must_be_public(client: TestClient, database_url: str) -> None:
    engine = create_engine(database_url)
    with Session(engine) as session:
        session.add(
            ConfigurationRecord(
                dataset_id="other-dataset",
                name="Private default",
                visibility=Visibility.PRIVATE,
                is_default=True,
                schema_version=1,
                body=BODY,
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
    engine.dispose()


def test_timestamps_are_timezone_aware(client: TestClient) -> None:
    created = client.post(
        "/api/v1/configurations",
        json={"name": "Tz", "config": BODY},
        headers={"X-User-Id": "alice"},
    ).json()
    assert created["createdAt"].endswith(("Z", "+00:00"))


def test_document_upgrade_chain() -> None:
    upgraders = {
        1: lambda d: {**d, "v2": True},
        2: lambda d: {**d, "v3": True},
    }
    upgraded = upgrade_document(1, {"a": 1}, target=3, upgraders=upgraders)
    assert upgraded == {"a": 1, "v2": True, "v3": True}


def test_document_from_the_future_is_rejected() -> None:
    with pytest.raises(UnsupportedSchemaVersion):
        upgrade_document(5, {}, target=1, upgraders={})
