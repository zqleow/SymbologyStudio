"""Request validation: document shape (Pydantic) and field checks (dataset metadata)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.field_catalog import StaticFieldCatalog
from app.main import create_app
from app.settings import Settings
from tests.conftest import as_user, make_body

API = "/api/v1"


def post(client: TestClient, config: dict[str, Any], name: str = "Test") -> Any:
    return client.post(
        f"{API}/configurations", json={"name": name, "config": config}, headers=as_user("alice")
    )


def error_locs(response: Any) -> list[str]:
    assert response.status_code == 422, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    return [e["loc"] for e in response.json()["errors"]]


@pytest.mark.parametrize(
    ("config", "expected_loc"),
    [
        pytest.param(
            make_body(
                symbolConfig={
                    "size": {
                        "field": "Height",
                        "stops": [{"value": 10, "size": 4}, {"value": 5, "size": 8}],
                    }
                }
            ),
            "body.config.symbolConfig.size",
            id="descending-stops",
        ),
        pytest.param(
            make_body(
                symbolConfig={"size": {"field": "Height", "stops": [{"value": 1, "size": 4}]}}
            ),
            "body.config.symbolConfig.size.stops",
            id="single-stop",
        ),
        pytest.param(
            make_body(
                symbolConfig={
                    "color": {
                        "field": "Height",
                        "stops": [{"value": 0, "color": "green"}, {"value": 1, "color": "#000000"}],
                    }
                }
            ),
            "body.config.symbolConfig.color.stops.0.color",
            id="named-colour",
        ),
        pytest.param(
            make_body(
                symbolConfig={
                    "size": {
                        "field": "Height",
                        "stops": [{"value": 0, "size": 0}, {"value": 1, "size": 4}],
                    }
                }
            ),
            "body.config.symbolConfig.size.stops.0.size",
            id="zero-size",
        ),
        pytest.param(
            make_body(tableConfig={"columns": ["Height", "Height"]}),
            "body.config.tableConfig",
            id="duplicate-columns",
        ),
        pytest.param(
            make_body(tableConfig={"columns": []}),
            "body.config.tableConfig.columns",
            id="no-columns",
        ),
        pytest.param(
            make_body(tableConfig={"columns": ["Height; DROP TABLE"]}),
            "body.config.tableConfig.columns.0",
            id="invalid-field-name",
        ),
        pytest.param(
            {**make_body(), "extra": True},
            "body.config.extra",
            id="unknown-property",
        ),
    ],
)
def test_shape_validation(client: TestClient, config: dict[str, Any], expected_loc: str) -> None:
    assert expected_loc in error_locs(post(client, config))


def test_blank_name_is_rejected(client: TestClient) -> None:
    assert "body.name" in error_locs(post(client, make_body(), name="   "))


def test_symbology_is_optional(client: TestClient) -> None:
    response = post(client, make_body(symbolConfig={}))
    assert response.status_code == 201
    assert response.json()["config"]["symbolConfig"] == {"size": None, "color": None}


def test_unknown_fields_are_rejected(client: TestClient) -> None:
    config = make_body(
        symbolConfig={
            "size": {"field": "Nope", "stops": [{"value": 0, "size": 4}, {"value": 1, "size": 8}]}
        },
        tableConfig={"columns": ["Height", "Missing"]},
    )
    assert error_locs(post(client, config)) == [
        "body.config.symbolConfig.size.field",
        "body.config.tableConfig.columns.1",
    ]


def test_text_field_cannot_drive_colour(client: TestClient) -> None:
    config = make_body(
        symbolConfig={
            "color": {
                "field": "Cmn_Name",
                "stops": [{"value": 0, "color": "#ffffff"}, {"value": 1, "color": "#000000"}],
            }
        }
    )
    response = post(client, config)
    assert error_locs(response) == ["body.config.symbolConfig.color.field"]
    assert "not numeric" in response.json()["errors"][0]["msg"]


def test_saving_still_works_when_field_catalog_is_unavailable(app_settings: Settings) -> None:
    app = create_app(app_settings, field_catalog=StaticFieldCatalog(None))
    with TestClient(app) as client:
        config = make_body(tableConfig={"columns": ["Anything"]})
        assert post(client, config).status_code == 201


def test_field_validation_can_be_disabled(app_settings: Settings) -> None:
    settings = app_settings.model_copy(update={"field_validation": False})
    app = create_app(settings, field_catalog=StaticFieldCatalog({}))
    with TestClient(app) as client:
        assert post(client, make_body(tableConfig={"columns": ["Anything"]})).status_code == 201


def test_dataset_fields_endpoint(client: TestClient) -> None:
    response = client.get(f"{API}/datasets/landscape-trees/fields")
    assert response.status_code == 200
    by_name = {f["name"]: f for f in response.json()}
    assert by_name["Height"]["numeric"] is True
    assert by_name["Cmn_Name"]["numeric"] is False


def test_dataset_fields_unavailable_is_503(app_settings: Settings) -> None:
    app = create_app(app_settings, field_catalog=StaticFieldCatalog(None))
    with TestClient(app) as client:
        assert client.get(f"{API}/datasets/landscape-trees/fields").status_code == 503
