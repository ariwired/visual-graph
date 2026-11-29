from fastapi import FastAPI
from fastapi.testclient import TestClient
from neo4j.exceptions import AuthError, ServiceUnavailable

from visual_graph.api.dependencies import get_graph_store


class FakeStore:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.checks = 0

    def check(self) -> None:
        self.checks += 1
        if self.error is not None:
            raise self.error


def test_live(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_routes_are_versioned(client: TestClient) -> None:
    assert client.get("/health/live").status_code == 404


def test_ready_without_credentials_is_unavailable(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "checks": {"neo4j": "not_configured"}}


def test_ready_ok_when_store_check_passes(app: FastAPI, client: TestClient) -> None:
    store = FakeStore()
    app.dependency_overrides[get_graph_store] = lambda: store

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"neo4j": "ok"}}
    assert store.checks == 1


def test_ready_reports_unreachable_database(app: FastAPI, client: TestClient) -> None:
    app.dependency_overrides[get_graph_store] = lambda: FakeStore(ServiceUnavailable("down"))

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json()["checks"] == {"neo4j": "ServiceUnavailable"}


def test_ready_does_not_leak_error_messages(app: FastAPI, client: TestClient) -> None:
    error = AuthError("secret detail")
    app.dependency_overrides[get_graph_store] = lambda: FakeStore(error)

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert "secret detail" not in response.text


def test_openapi_lists_versioned_health_routes(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert "/api/v1/health/live" in paths
    assert "/api/v1/health/ready" in paths
