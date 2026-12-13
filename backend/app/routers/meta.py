"""Health check and dataset metadata."""

from fastapi import APIRouter, Request
from sqlalchemy import text

from app.datasets import get_dataset, list_datasets
from app.deps import SessionDep
from app.errors import NotFoundError, UnavailableError, problem_responses
from app.field_catalog import FieldCatalog
from app.schemas import DatasetRead, FieldRead, Health

router = APIRouter()


@router.get("/health", response_model=Health, tags=["meta"], summary="Health check")
def health(session: SessionDep) -> Health:
    session.execute(text("SELECT 1"))
    return Health(status="ok", database=session.get_bind().dialect.name)


@router.get(
    "/datasets",
    response_model=list[DatasetRead],
    tags=["datasets"],
    summary="List datasets that can be configured",
)
def get_datasets() -> list[DatasetRead]:
    return [DatasetRead(id=d.id, title=d.title, url=d.url) for d in list_datasets()]


@router.get(
    "/datasets/{dataset_id}/fields",
    response_model=list[FieldRead],
    tags=["datasets"],
    summary="List a dataset's fields",
    description="The fields a configuration may reference, as read from ArcGIS (cached).",
    responses=problem_responses(404, 422, 503),
)
def get_dataset_fields(dataset_id: str, request: Request) -> list[FieldRead]:
    dataset = get_dataset(dataset_id)
    if dataset is None:
        raise NotFoundError(f"Unknown dataset '{dataset_id}'.")
    catalog: FieldCatalog = request.app.state.field_catalog
    fields = catalog.get_fields(dataset)
    if fields is None:
        raise UnavailableError("The dataset's field list is temporarily unavailable.")
    return [
        FieldRead(name=f.name, alias=f.alias, type=f.type, numeric=f.numeric)
        for f in fields.values()
    ]
