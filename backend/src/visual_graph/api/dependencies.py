"""FastAPI dependencies shared by routers."""

from fastapi import Request

from visual_graph.graph.store import GraphStore


def get_graph_store(request: Request) -> GraphStore | None:
    """The process-wide store, or ``None`` when Neo4j credentials are not configured."""
    store: GraphStore | None = getattr(request.app.state, "graph_store", None)
    return store
