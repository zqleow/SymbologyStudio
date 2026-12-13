"""Business rules for configurations: who can see, create and share what.

Access rules
------------
* The default configuration is a public system configuration (no owner).
* ``private``: only the owner can read it.
* ``unlisted``: the owner, plus anyone who has its share link (``/shared/{slug}``).
* ``public``: everyone; it also appears in everyone's lists.
* Configuration content is immutable once saved. That makes a share link a
  stable snapshot: whoever opened it will never see it change underneath them.
  To change something, users save a new configuration (``sourceId`` records
  where it came from). Update/delete endpoints are out of scope for the brief;
  see the README for how they would fit (e.g. versioned revisions).
* Visibility can only widen (private -> unlisted -> public). Withdrawing a share
  would break links other people rely on, so it is left out until there is a
  product decision on how to handle that.
"""

import logging
import secrets
import uuid
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy.exc import IntegrityError

from app.datasets import Dataset, get_dataset
from app.errors import (
    ConflictError,
    ForbiddenError,
    InvalidConfigurationError,
    NotFoundError,
    UnauthenticatedError,
)
from app.field_catalog import FieldCatalog
from app.models import ConfigurationRecord, Visibility, utcnow
from app.repository import ConfigurationRepository
from app.schema_versions import CURRENT_SCHEMA_VERSION, upgrade_document
from app.schemas import (
    ConfigurationBody,
    ConfigurationCreate,
    ConfigurationRead,
    ConfigurationSummary,
    Page,
)

logger = logging.getLogger(__name__)

_VISIBILITY_RANK = {Visibility.PRIVATE: 0, Visibility.UNLISTED: 1, Visibility.PUBLIC: 2}


class ListScope(StrEnum):
    MINE = "mine"  # owned by the caller, any visibility
    PUBLIC = "public"  # public configurations, including the default
    ALL = "all"  # both of the above


@dataclass(frozen=True)
class User:
    """The caller. Identity is simulated (X-User-Id header); see ADR 0004."""

    id: str


class ConfigurationService:
    def __init__(
        self,
        repository: ConfigurationRepository,
        field_catalog: FieldCatalog,
        *,
        field_validation: bool = True,
    ) -> None:
        self._repo = repository
        self._catalog = field_catalog
        self._field_validation = field_validation

    # --- Reads ---------------------------------------------------------------

    def get_default(self, dataset_id: str) -> ConfigurationRead:
        self._require_dataset(dataset_id)
        record = self._repo.get_default(dataset_id)
        if record is None:
            raise NotFoundError(f"No default configuration for dataset '{dataset_id}'.")
        return self._to_read(record)

    def get(self, config_id: uuid.UUID, user: User | None) -> ConfigurationRead:
        record = self._repo.get(config_id)
        # Unlisted configurations are only reachable through their share link, and
        # 404 (not 403) avoids revealing that a private configuration exists.
        if record is None or not self._can_read_by_id(record, user):
            raise NotFoundError("Configuration not found.")
        return self._to_read(record)

    def get_shared(self, slug: str) -> ConfigurationRead:
        record = self._repo.get_by_share_slug(slug)
        if record is None or record.visibility == Visibility.PRIVATE:
            raise NotFoundError("Shared configuration not found.")
        return self._to_read(record)

    def list(
        self,
        dataset_id: str,
        scope: ListScope,
        user: User | None,
        *,
        limit: int,
        offset: int,
    ) -> Page[ConfigurationSummary]:
        self._require_dataset(dataset_id)
        if scope == ListScope.MINE and user is None:
            raise UnauthenticatedError("Listing your configurations requires X-User-Id.")

        owner_id = user.id if user is not None and scope != ListScope.PUBLIC else None
        include_public = scope != ListScope.MINE
        records, total = self._repo.list(
            dataset_id,
            owner_id=owner_id,
            include_public=include_public,
            limit=limit,
            offset=offset,
        )
        return Page[ConfigurationSummary](
            items=[self._to_summary(r) for r in records],
            total=total,
            limit=limit,
            offset=offset,
        )

    # --- Writes --------------------------------------------------------------

    def create(self, payload: ConfigurationCreate, user: User) -> ConfigurationRead:
        dataset = self._require_dataset(payload.dataset_id)
        self._validate_fields(dataset, payload.config)

        if payload.source_id is not None:
            source = self._repo.get(payload.source_id)
            # A share-link (unlisted) source is fine: the caller has seen it.
            readable = source is not None and (
                self._can_read_by_id(source, user) or source.visibility == Visibility.UNLISTED
            )
            if not readable:
                raise InvalidConfigurationError(
                    "sourceId does not refer to a configuration you can access.",
                    [{"loc": "body.sourceId", "msg": "Unknown or inaccessible configuration."}],
                )

        record = ConfigurationRecord(
            dataset_id=dataset.id,
            name=payload.name,
            description=payload.description or None,
            owner_id=user.id,
            visibility=Visibility.PRIVATE,
            is_default=False,
            schema_version=CURRENT_SCHEMA_VERSION,
            body=payload.config.model_dump(mode="json", by_alias=True, exclude_none=True),
            source_id=payload.source_id,
        )
        self._repo.add(record)
        self._repo.commit()
        logger.info("Configuration %s created by %s", record.id, user.id)
        return self._to_read(record)

    def publish(
        self, config_id: uuid.UUID, visibility: Visibility, user: User
    ) -> ConfigurationRead:
        record = self._repo.get(config_id)
        if record is None or not self._can_read_by_id(record, user):
            raise NotFoundError("Configuration not found.")
        if record.owner_id != user.id:
            raise ForbiddenError("Only the owner can share a configuration.")

        current = Visibility(record.visibility)
        if _VISIBILITY_RANK[visibility] < _VISIBILITY_RANK[current]:
            raise ConflictError(f"Configuration is already {current}; visibility can only widen.")
        if visibility == current:
            return self._to_read(record)  # idempotent

        record.visibility = visibility
        record.published_at = record.published_at or utcnow()
        record.share_slug = record.share_slug or _new_share_slug()
        try:
            self._repo.commit()
        except IntegrityError:  # pragma: no cover - 72-bit slug collision
            self._repo.rollback()
            raise ConflictError("Could not allocate a share link; please retry.") from None
        logger.info("Configuration %s shared as %s by %s", record.id, visibility, user.id)
        return self._to_read(record)

    # --- Helpers -------------------------------------------------------------

    @staticmethod
    def _require_dataset(dataset_id: str) -> Dataset:
        dataset = get_dataset(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Unknown dataset '{dataset_id}'.")
        return dataset

    @staticmethod
    def _can_read_by_id(record: ConfigurationRecord, user: User | None) -> bool:
        if record.visibility == Visibility.PUBLIC:
            return True
        return user is not None and record.owner_id == user.id

    def _validate_fields(self, dataset: Dataset, body: ConfigurationBody) -> None:
        """Check referenced fields exist, and size/colour fields are numeric."""
        if not self._field_validation:
            return
        fields = self._catalog.get_fields(dataset)
        if fields is None:
            # Fail open: saving still works if ArcGIS is unreachable (see README).
            logger.warning("Field catalog unavailable; skipping field validation.")
            return

        errors: list[dict[str, str]] = []
        for kind, variable in (
            ("size", body.symbol_config.size),
            ("color", body.symbol_config.color),
        ):
            if variable is None:
                continue
            loc = f"body.config.symbolConfig.{kind}.field"
            info = fields.get(variable.field)
            if info is None:
                errors.append({"loc": loc, "msg": f"Unknown field '{variable.field}'."})
            elif not info.numeric:
                errors.append(
                    {"loc": loc, "msg": f"Field '{variable.field}' is not numeric ({info.type})."}
                )
        for index, column in enumerate(body.table_config.columns):
            if column not in fields:
                errors.append(
                    {
                        "loc": f"body.config.tableConfig.columns.{index}",
                        "msg": f"Unknown field '{column}'.",
                    }
                )
        if errors:
            raise InvalidConfigurationError(
                f"The configuration does not match dataset '{dataset.id}'.", errors
            )

    @staticmethod
    def _to_summary(record: ConfigurationRecord) -> ConfigurationSummary:
        return ConfigurationSummary(
            id=record.id,
            name=record.name,
            description=record.description,
            dataset_id=record.dataset_id,
            owner_id=record.owner_id,
            visibility=Visibility(record.visibility),
            is_default=record.is_default,
            share_slug=record.share_slug,
            source_id=record.source_id,
            created_at=record.created_at,
            published_at=record.published_at,
        )

    def _to_read(self, record: ConfigurationRecord) -> ConfigurationRead:
        document = upgrade_document(record.schema_version, record.body)
        return ConfigurationRead(
            **self._to_summary(record).model_dump(),
            schema_version=CURRENT_SCHEMA_VERSION,
            config=ConfigurationBody.model_validate(document),
        )


def _new_share_slug() -> str:
    return secrets.token_urlsafe(9)  # 12 URL-safe characters, 72 bits of randomness
