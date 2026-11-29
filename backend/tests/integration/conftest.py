"""Shared fixtures for tests that need a running Neo4j (``pytest -m integration``).

Tests only create and delete their own data, so they are safe to run against a
development database.
"""

from collections.abc import Iterator

import pytest
from neo4j import Driver

from visual_graph.config import Settings
from visual_graph.graph.connection import create_driver
from visual_graph.graph.schema import apply_schema
from visual_graph.graph.seed import remove_sample_scene, seed_sample_scene


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="session")
def database(settings: Settings) -> str:
    return settings.neo4j_database


@pytest.fixture(scope="session")
def driver(settings: Settings, database: str) -> Iterator[Driver]:
    drv = create_driver(settings)
    apply_schema(drv, database)
    yield drv
    drv.close()


@pytest.fixture(scope="module")
def sample_scene(driver: Driver, database: str) -> Iterator[None]:
    """The sample scene, loaded once per test module and removed afterwards."""
    remove_sample_scene(driver, database)
    seed_sample_scene(driver, database)
    yield
    remove_sample_scene(driver, database)
