import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from visual_graph.main import create_app


@pytest.fixture
def app() -> FastAPI:
    """App without running the lifespan: no Neo4j connection is attempted."""
    return create_app()


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)
