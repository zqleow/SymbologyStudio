"""Registry of datasets that configurations can target.

Every configuration carries a ``dataset_id`` so the service is not tied to the
single Landscape Trees layer. Today the registry is a constant; to let admins add
datasets at runtime, move it into a ``datasets`` table and keep this module's
interface (``get_dataset`` / ``list_datasets``) unchanged.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Dataset:
    id: str
    title: str
    url: str


DEFAULT_DATASET_ID = "landscape-trees"

_DATASETS: dict[str, Dataset] = {
    DEFAULT_DATASET_ID: Dataset(
        id=DEFAULT_DATASET_ID,
        title="Landscape Trees",
        url=(
            "https://services.arcgis.com/V6ZHFr6zdgNZuVG0/arcgis/rest/services/"
            "Landscape_Trees/FeatureServer/0"
        ),
    ),
}


def get_dataset(dataset_id: str) -> Dataset | None:
    return _DATASETS.get(dataset_id)


def list_datasets() -> list[Dataset]:
    return list(_DATASETS.values())
