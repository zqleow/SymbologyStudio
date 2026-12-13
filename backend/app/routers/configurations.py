import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.datasets import DEFAULT_DATASET_ID
from app.deps import CurrentUser, OptionalUser, ServiceDep
from app.errors import problem_responses
from app.schemas import (
    ConfigurationCreate,
    ConfigurationRead,
    ConfigurationSummary,
    Page,
    PublishRequest,
)
from app.service import ListScope

router = APIRouter(tags=["configurations"])

DatasetQuery = Annotated[str, Query(alias="datasetId", description="Dataset to work with.")]


@router.get(
    "/configurations",
    response_model=Page[ConfigurationSummary],
    summary="List configurations",
    description=(
        "`scope=mine`: your own configurations (any visibility; needs X-User-Id). "
        "`scope=public`: configurations shared with everyone, including the default. "
        "`scope=all` (default): both."
    ),
    responses=problem_responses(401, 404, 422),
)
def list_configurations(
    service: ServiceDep,
    user: OptionalUser,
    dataset_id: DatasetQuery = DEFAULT_DATASET_ID,
    scope: ListScope = ListScope.ALL,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ConfigurationSummary]:
    return service.list(dataset_id, scope, user, limit=limit, offset=offset)


@router.get(
    "/configurations/default",
    response_model=ConfigurationRead,
    summary="Get the default configuration",
    description="The configuration the app applies on first load.",
    responses=problem_responses(404, 422),
)
def get_default_configuration(
    service: ServiceDep, dataset_id: DatasetQuery = DEFAULT_DATASET_ID
) -> ConfigurationRead:
    return service.get_default(dataset_id)


@router.get(
    "/configurations/{config_id}",
    response_model=ConfigurationRead,
    summary="Get a configuration",
    description="Readable if it is public, or if you own it. Unlisted ones are "
    "opened through `/shared/{shareSlug}`.",
    responses=problem_responses(404, 422),
)
def get_configuration(
    config_id: uuid.UUID, service: ServiceDep, user: OptionalUser
) -> ConfigurationRead:
    return service.get(config_id, user)


@router.post(
    "/configurations",
    response_model=ConfigurationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Save a new configuration",
    description="Saved as private to the caller. Field names are checked against the dataset.",
    responses=problem_responses(401, 404, 422),
)
def create_configuration(
    payload: ConfigurationCreate,
    service: ServiceDep,
    user: CurrentUser,
    response: Response,
) -> ConfigurationRead:
    created = service.create(payload, user)
    response.headers["Location"] = f"/api/v1/configurations/{created.id}"
    return created


@router.post(
    "/configurations/{config_id}/publish",
    response_model=ConfigurationRead,
    summary="Share a configuration",
    description=(
        "Owner only. `unlisted` creates a share link; `public` also lists it for every "
        "user. Repeating the same visibility is a no-op; narrowing it returns 409."
    ),
    responses=problem_responses(401, 403, 404, 409, 422),
)
def publish_configuration(
    config_id: uuid.UUID,
    payload: PublishRequest,
    service: ServiceDep,
    user: CurrentUser,
) -> ConfigurationRead:
    return service.publish(config_id, payload.visibility, user)


@router.get(
    "/shared/{share_slug}",
    response_model=ConfigurationRead,
    summary="Open a shared configuration",
    description="Resolves a share link. Works for unlisted and public configurations.",
    responses=problem_responses(404, 422),
)
def get_shared_configuration(share_slug: str, service: ServiceDep) -> ConfigurationRead:
    return service.get_shared(share_slug)
