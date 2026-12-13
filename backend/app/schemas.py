"""API request/response models.

These Pydantic models are the single source of truth for the API contract:
FastAPI publishes them as OpenAPI, and the frontend generates its TypeScript
types from that document (``pnpm gen:api``). All JSON uses camelCase to match
the configuration format supplied with the starter app.
"""

import uuid
from datetime import datetime
from itertools import pairwise
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    StringConstraints,
    model_validator,
)
from pydantic.alias_generators import to_camel

from app.datasets import DEFAULT_DATASET_ID
from app.models import Visibility


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


FieldName = Annotated[
    str,
    StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,63}$"),
    Field(description="Name of a field (attribute) in the dataset.", examples=["Height"]),
]
HexColor = Annotated[
    str,
    StringConstraints(pattern=r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$"),
    Field(description="Colour as #RRGGBB or #RRGGBBAA.", examples=["#1a9850"]),
]


# --- Configuration document (the starter app's schema, with validation) -------


class SizeStop(ApiModel):
    value: FiniteFloat
    size: Annotated[float, Field(gt=0, le=100, description="Marker size in points.")]


class ColorStop(ApiModel):
    value: FiniteFloat
    color: HexColor


def _check_ascending(values: list[float]) -> None:
    if any(b <= a for a, b in pairwise(values)):
        raise ValueError("stop values must be strictly ascending")


class SizeVariable(ApiModel):
    """Point size interpolated between stops of a numeric field."""

    field: FieldName
    stops: Annotated[list[SizeStop], Field(min_length=2, max_length=8)]

    @model_validator(mode="after")
    def _ascending(self) -> Self:
        _check_ascending([s.value for s in self.stops])
        return self


class ColorVariable(ApiModel):
    """Point colour interpolated between stops of a numeric field."""

    field: FieldName
    stops: Annotated[list[ColorStop], Field(min_length=2, max_length=8)]

    @model_validator(mode="after")
    def _ascending(self) -> Self:
        _check_ascending([s.value for s in self.stops])
        return self


class SymbolConfig(ApiModel):
    """How points are drawn. Leave both out to use a single fixed symbol."""

    size: SizeVariable | None = None
    color: ColorVariable | None = None


class TableConfig(ApiModel):
    """Visible attribute-table columns, in display order. Unlisted fields are hidden."""

    columns: Annotated[list[FieldName], Field(min_length=1, max_length=200)]

    @model_validator(mode="after")
    def _unique(self) -> Self:
        if len(set(self.columns)) != len(self.columns):
            raise ValueError("columns must not contain duplicates")
        return self


class ConfigurationBody(ApiModel):
    """The display settings themselves: map symbology plus table layout."""

    symbol_config: SymbolConfig
    table_config: TableConfig


# --- Resources ----------------------------------------------------------------

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class ConfigurationCreate(ApiModel):
    name: Name
    description: Description | None = None
    dataset_id: str = DEFAULT_DATASET_ID
    config: ConfigurationBody
    source_id: uuid.UUID | None = Field(
        default=None,
        description="Configuration this one was based on (for 'save a copy'). "
        "Must be visible to the caller.",
    )


class PublishRequest(ApiModel):
    visibility: Literal[Visibility.UNLISTED, Visibility.PUBLIC] = Field(
        description="'unlisted': anyone with the share link can open it. "
        "'public': also listed for every user. Visibility can only widen."
    )


class ConfigurationSummary(ApiModel):
    id: uuid.UUID
    name: str
    description: str | None
    dataset_id: str
    owner_id: str | None = Field(description="Null for system configurations.")
    visibility: Visibility
    is_default: bool
    share_slug: str | None = Field(description="Present once the configuration is shared.")
    source_id: uuid.UUID | None
    created_at: datetime
    published_at: datetime | None


class ConfigurationRead(ConfigurationSummary):
    schema_version: int
    config: ConfigurationBody


class Page[T](ApiModel):
    items: list[T]
    total: int
    limit: int
    offset: int


class DatasetRead(ApiModel):
    id: str
    title: str
    url: str


class FieldRead(ApiModel):
    name: str
    alias: str
    type: str
    numeric: bool


class Health(ApiModel):
    status: Literal["ok"]
    database: str


class ProblemDetail(BaseModel):
    """Error body following RFC 9457 (application/problem+json)."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    errors: list[dict[str, str]] | None = Field(
        default=None, description="Per-field validation errors: {loc, msg}."
    )
