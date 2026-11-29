"""Process-wide handle to the Neo4j database used by the API."""

from __future__ import annotations

import logging
import threading

from neo4j import Driver

from visual_graph.config import Settings
from visual_graph.graph.connection import create_driver, verify_connection
from visual_graph.graph.schema import apply_schema

logger = logging.getLogger(__name__)


class GraphStore:
    """Owns the driver, knows the target database and whether the schema is applied."""

    def __init__(self, driver: Driver, database: str) -> None:
        self.driver = driver
        self.database = database
        self._schema_applied = False
        self._lock = threading.Lock()

    @classmethod
    def from_settings(cls, settings: Settings) -> GraphStore:
        return cls(create_driver(settings), settings.neo4j_database)

    @property
    def schema_applied(self) -> bool:
        return self._schema_applied

    def ping(self) -> None:
        """Raise if Neo4j is unreachable or the credentials are wrong."""
        verify_connection(self.driver, self.database)

    def ensure_schema(self) -> None:
        """Apply the schema once per process; later calls are no-ops."""
        if self._schema_applied:
            return
        with self._lock:
            if self._schema_applied:
                return
            apply_schema(self.driver, self.database)
            self._schema_applied = True
            logger.info("Neo4j schema applied")

    def check(self) -> None:
        """Readiness check: connectivity plus schema."""
        self.ping()
        self.ensure_schema()

    def close(self) -> None:
        self.driver.close()
