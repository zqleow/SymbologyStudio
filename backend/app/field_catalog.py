"""Field metadata for datasets, used to validate configurations on the server.

The browser already knows the layer's fields, but the API must not trust the
client: a configuration that names a missing or non-numeric field would save
successfully and then render nothing for everyone who opens it.
"""

import logging
import threading
import time
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.datasets import Dataset

logger = logging.getLogger(__name__)

NUMERIC_FIELD_TYPES = frozenset(
    {
        "esriFieldTypeOID",
        "esriFieldTypeSmallInteger",
        "esriFieldTypeInteger",
        "esriFieldTypeBigInteger",
        "esriFieldTypeSingle",
        "esriFieldTypeDouble",
    }
)


@dataclass(frozen=True)
class FieldInfo:
    name: str
    alias: str
    type: str

    @property
    def numeric(self) -> bool:
        return self.type in NUMERIC_FIELD_TYPES


class FieldCatalog(Protocol):
    def get_fields(self, dataset: Dataset) -> dict[str, FieldInfo] | None:
        """Return the dataset's fields by name, or ``None`` if they cannot be loaded."""
        ...


class ArcGISFieldCatalog:
    """Reads field metadata from an ArcGIS FeatureServer layer and caches it.

    If the service cannot be reached, ``get_fields`` returns ``None`` and callers
    fail open (save without field checks). Availability of the configuration API
    is judged more important than the extra check; see the README trade-offs.
    """

    def __init__(self, ttl_seconds: int = 3600, timeout_seconds: float = 5.0) -> None:
        self._ttl = ttl_seconds
        self._timeout = timeout_seconds
        self._cache: dict[str, tuple[float, dict[str, FieldInfo]]] = {}
        self._lock = threading.Lock()

    def get_fields(self, dataset: Dataset) -> dict[str, FieldInfo] | None:
        now = time.monotonic()
        with self._lock:
            cached = self._cache.get(dataset.id)
            if cached and cached[0] > now:
                return cached[1]

        fields = self._fetch(dataset)
        if fields is not None:
            with self._lock:
                self._cache[dataset.id] = (now + self._ttl, fields)
        return fields

    def _fetch(self, dataset: Dataset) -> dict[str, FieldInfo] | None:
        try:
            response = httpx.get(dataset.url, params={"f": "json"}, timeout=self._timeout)
            response.raise_for_status()
            payload = response.json()
            return {
                f["name"]: FieldInfo(
                    name=f["name"], alias=f.get("alias") or f["name"], type=f["type"]
                )
                for f in payload["fields"]
            }
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            logger.warning("Could not load fields for dataset %s: %s", dataset.id, exc)
            return None


class StaticFieldCatalog:
    """Fixed field list. Used in tests, and handy for offline development."""

    def __init__(self, fields: dict[str, dict[str, FieldInfo]] | None) -> None:
        self._fields = fields

    def get_fields(self, dataset: Dataset) -> dict[str, FieldInfo] | None:
        if self._fields is None:
            return None
        return self._fields.get(dataset.id)
