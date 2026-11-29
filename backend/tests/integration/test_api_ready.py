import pytest
from fastapi.testclient import TestClient

from visual_graph.config import Settings
from visual_graph.graph.schema import EXPECTED_CONSTRAINTS, existing_schema
from visual_graph.graph.store import GraphStore
from visual_graph.main import create_app

pytestmark = pytest.mark.integration


def test_ready_endpoint_against_real_database(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"neo4j": "ok"}}


def test_store_check_applies_schema(settings: Settings) -> None:
    store = GraphStore.from_settings(settings)
    try:
        store.check()

        constraints, _ = existing_schema(store.driver, store.database)
        assert store.schema_applied
        assert EXPECTED_CONSTRAINTS <= constraints
    finally:
        store.close()


def test_ready_is_unavailable_when_database_is_unreachable(settings: Settings) -> None:
    unreachable = settings.model_copy(
        update={"neo4j_uri": "bolt://127.0.0.1:1", "neo4j_connection_timeout": 2.0}
    )

    with TestClient(create_app(unreachable)) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "checks": {"neo4j": "ServiceUnavailable"}}
