import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from neo4j.exceptions import DriverError, Neo4jError

from visual_graph.api.dependencies import get_graph_store
from visual_graph.graph.store import GraphStore

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def live() -> dict[str, str]:
    """The process is up. Does not touch dependencies."""
    return {"status": "ok"}


@router.get("/ready")
def ready(
    response: Response,
    store: Annotated[GraphStore | None, Depends(get_graph_store)],
) -> dict[str, object]:
    """Dependencies are usable: Neo4j answers and the schema is applied."""
    if store is None:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unavailable", "checks": {"neo4j": "not_configured"}}
    try:
        store.check()
    except (DriverError, Neo4jError) as exc:
        logger.warning("Readiness check failed: %s", type(exc).__name__)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unavailable", "checks": {"neo4j": type(exc).__name__}}
    return {"status": "ok", "checks": {"neo4j": "ok"}}
