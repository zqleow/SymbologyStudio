"""Versioning for the stored configuration document.

Every stored ``body`` records the ``schema_version`` it was written with. When
the document shape changes (for example, adding per-category symbols or column
labels), bump ``CURRENT_SCHEMA_VERSION`` and register a function that upgrades
a version-N document to N+1. Old rows are upgraded when read, so the database
never needs a big rewrite and old share links keep working.
"""

from collections.abc import Callable
from typing import Any

Document = dict[str, Any]

CURRENT_SCHEMA_VERSION = 1

# Maps version N to a function that turns a version-N document into version N+1.
# Example for a future v2:
#     UPGRADERS[1] = lambda doc: {**doc, "tableConfig": {**doc["tableConfig"], "labels": {}}}
UPGRADERS: dict[int, Callable[[Document], Document]] = {}


class UnsupportedSchemaVersion(ValueError):
    pass


def upgrade_document(
    version: int,
    document: Document,
    *,
    target: int = CURRENT_SCHEMA_VERSION,
    upgraders: dict[int, Callable[[Document], Document]] | None = None,
) -> Document:
    steps = UPGRADERS if upgraders is None else upgraders
    if version > target:
        raise UnsupportedSchemaVersion(
            f"Document version {version} is newer than supported version {target}."
        )
    while version < target:
        if version not in steps:
            raise UnsupportedSchemaVersion(f"No upgrade path from version {version}.")
        document = steps[version](document)
        version += 1
    return document
