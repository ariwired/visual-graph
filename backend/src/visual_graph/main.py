import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from neo4j.exceptions import DriverError, Neo4jError

from visual_graph import __version__
from visual_graph.api.router import api_router
from visual_graph.config import Settings, get_settings
from visual_graph.graph.connection import MissingCredentialsError
from visual_graph.graph.store import GraphStore

logger = logging.getLogger(__name__)


def _open_graph_store(settings: Settings) -> GraphStore | None:
    """Create the store and try to apply the schema.

    The API must start even when Neo4j is down or not configured: liveness stays
    green and readiness reports the problem (and retries the schema) until fixed.
    """
    try:
        store = GraphStore.from_settings(settings)
    except MissingCredentialsError:
        logger.warning("NEO4J_PASSWORD is not set; graph features are unavailable")
        return None
    try:
        store.ensure_schema()
    except (DriverError, Neo4jError) as exc:
        logger.warning("Could not apply Neo4j schema at startup: %s", type(exc).__name__)
    return store


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.graph_store = _open_graph_store(settings)
        try:
            yield
        finally:
            if app.state.graph_store is not None:
                app.state.graph_store.close()

    app = FastAPI(title=settings.app_name, version=__version__, lifespan=lifespan)
    app.state.graph_store = None
    app.include_router(api_router)
    return app
