"""Data access for configurations.

This is the only module that builds queries. Keeping SQL here means switching
databases, adding caching, or moving to another store touches one file.
"""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.models import ConfigurationRecord, Visibility


class ConfigurationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, record: ConfigurationRecord) -> ConfigurationRecord:
        self._session.add(record)
        self._session.flush()
        return record

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def get(self, config_id: uuid.UUID) -> ConfigurationRecord | None:
        return self._session.get(ConfigurationRecord, config_id)

    def get_by_share_slug(self, slug: str) -> ConfigurationRecord | None:
        stmt = select(ConfigurationRecord).where(ConfigurationRecord.share_slug == slug)
        return self._session.scalars(stmt).one_or_none()

    def get_default(self, dataset_id: str) -> ConfigurationRecord | None:
        stmt = select(ConfigurationRecord).where(
            ConfigurationRecord.dataset_id == dataset_id,
            ConfigurationRecord.is_default.is_(True),
        )
        return self._session.scalars(stmt).one_or_none()

    def list(
        self,
        dataset_id: str,
        *,
        owner_id: str | None,
        include_public: bool,
        limit: int,
        offset: int,
    ) -> tuple[list[ConfigurationRecord], int]:
        """Configurations owned by ``owner_id`` and/or public ones.

        Ordered with the default first, then newest first.
        """
        conditions: list[ColumnElement[bool]] = []
        if owner_id is not None:
            conditions.append(ConfigurationRecord.owner_id == owner_id)
        if include_public:
            conditions.append(ConfigurationRecord.visibility == Visibility.PUBLIC)
        if not conditions:
            return [], 0

        where = (ConfigurationRecord.dataset_id == dataset_id, or_(*conditions))
        total = self._session.scalar(
            select(func.count()).select_from(ConfigurationRecord).where(*where)
        )
        stmt = (
            select(ConfigurationRecord)
            .where(*where)
            .order_by(
                ConfigurationRecord.is_default.desc(),
                ConfigurationRecord.created_at.desc(),
                ConfigurationRecord.id,
            )
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(stmt)), total or 0
