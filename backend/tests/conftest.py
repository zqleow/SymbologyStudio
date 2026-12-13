"""Test fixtures.

Tests run against SQLite by default. Set TEST_DATABASE_URL to run the same
suite against PostgreSQL (CI does both), e.g.

    TEST_DATABASE_URL=postgresql+psycopg://app:app@localhost:5432/test uv run pytest
"""

import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.field_catalog import FieldInfo, StaticFieldCatalog
from app.main import create_app
from app.settings import Settings

FIELDS = {
    "landscape-trees": {
        f.name: f
        for f in [
            FieldInfo("FID", "FID", "esriFieldTypeOID"),
            FieldInfo("Tree_ID", "Tree ID", "esriFieldTypeInteger"),
            FieldInfo("Cmn_Name", "Common name", "esriFieldTypeString"),
            FieldInfo("Sci_Name", "Scientific name", "esriFieldTypeString"),
            FieldInfo("Condition", "Condition", "esriFieldTypeString"),
            FieldInfo("Height", "Height", "esriFieldTypeInteger"),
            FieldInfo("C_Storage", "Carbon storage", "esriFieldTypeInteger"),
            FieldInfo("Native", "Native", "esriFieldTypeString"),
            FieldInfo("Land_Use", "Land use", "esriFieldTypeString"),
            FieldInfo("Leaf_Area", "Leaf area", "esriFieldTypeInteger"),
            FieldInfo("LAI", "Leaf area index", "esriFieldTypeDouble"),
        ]
    }
}


def _reset_postgres(url: str) -> None:
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    engine.dispose()


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        _reset_postgres(url)
        return url
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def field_catalog() -> StaticFieldCatalog:
    return StaticFieldCatalog(FIELDS)


@pytest.fixture
def app_settings(database_url: str) -> Settings:
    return Settings(database_url=database_url, field_validation=True, auto_migrate=True)


@pytest.fixture
def client(app_settings: Settings, field_catalog: StaticFieldCatalog) -> Iterator[TestClient]:
    app = create_app(app_settings, field_catalog=field_catalog)
    with TestClient(app) as test_client:  # runs startup, i.e. migrations
        yield test_client


def as_user(user_id: str) -> dict[str, str]:
    return {"X-User-Id": user_id}


def make_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "symbolConfig": {
            "size": {
                "field": "Height",
                "stops": [{"value": 0, "size": 4}, {"value": 100, "size": 20}],
            },
            "color": {
                "field": "Leaf_Area",
                "stops": [{"value": 0, "color": "#ffffff"}, {"value": 40000, "color": "#00aa00"}],
            },
        },
        "tableConfig": {"columns": ["Cmn_Name", "Height"]},
    }
    body.update(overrides)
    return body


def create_config(
    client: TestClient, user: str = "alice", name: str = "My config", **extra: Any
) -> dict[str, Any]:
    payload = {"name": name, "config": make_body(), **extra}
    response = client.post("/api/v1/configurations", json=payload, headers=as_user(user))
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result
