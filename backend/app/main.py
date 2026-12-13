"""Application factory.

Run with:  uv run uvicorn app.main:create_app --factory --reload
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import create_db_engine, create_session_factory, run_migrations
from app.errors import register_exception_handlers
from app.field_catalog import ArcGISFieldCatalog, FieldCatalog
from app.routers import configurations, meta
from app.settings import Settings, get_settings

API_PREFIX = "/api/v1"

DESCRIPTION = """
Stores **configurations** that control how a dataset is shown in the map
(point size and colour) and in the attribute table (column order and visibility).

* One **default** configuration per dataset is applied when the app starts.
* Users **save** their own configurations (private by default) and reopen them later.
* Owners **share** them: `unlisted` (anyone with the link) or `public` (listed for everyone).

Identity is simulated with the `X-User-Id` header. Errors use
[RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) problem details.
"""


def create_app(
    settings: Settings | None = None, field_catalog: FieldCatalog | None = None
) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=logging.INFO)
    engine = create_db_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if settings.auto_migrate:
            run_migrations(settings.database_url)
        yield
        engine.dispose()

    app = FastAPI(
        title="Symbology Studio API",
        version="1.0.0",
        description=DESCRIPTION,
        lifespan=lifespan,
        # Stable, readable operation ids (e.g. `list_configurations`) for generated clients.
        generate_unique_id_function=lambda route: route.name,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.field_catalog = field_catalog or ArcGISFieldCatalog(
        ttl_seconds=settings.field_catalog_ttl_seconds
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-User-Id"],
        expose_headers=["Location"],
    )
    register_exception_handlers(app)
    app.include_router(meta.router, prefix=API_PREFIX)
    app.include_router(configurations.router, prefix=API_PREFIX)
    return app
