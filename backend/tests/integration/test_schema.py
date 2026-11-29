import uuid
from collections.abc import Iterator

import pytest
from neo4j import Driver
from neo4j.exceptions import ConstraintError

from visual_graph.graph.schema import (
    EXPECTED_CONSTRAINTS,
    EXPECTED_INDEXES,
    apply_schema,
    existing_schema,
)

pytestmark = pytest.mark.integration

TEST_LABEL_PROPERTIES = [
    ("Image", "id"),
    ("Image", "sha256"),
    ("InferenceRun", "id"),
    ("ObjectInstance", "id"),
    ("ObjectClass", "name"),
    ("ModelArtifact", "weights_id"),
]


@pytest.fixture
def marker(driver: Driver, database: str) -> Iterator[str]:
    """A unique value for test nodes; every node tagged with it is deleted afterwards."""
    value = f"schema-test-{uuid.uuid4()}"
    yield value
    driver.execute_query(
        "MATCH (n {schema_test: $marker}) DETACH DELETE n", marker=value, database_=database
    )


def test_schema_creates_constraints_and_indexes(driver: Driver, database: str) -> None:
    apply_schema(driver, database)

    constraints, indexes = existing_schema(driver, database)

    assert EXPECTED_CONSTRAINTS <= constraints
    assert EXPECTED_INDEXES <= indexes


def test_schema_is_idempotent(driver: Driver, database: str) -> None:
    apply_schema(driver, database)
    before = existing_schema(driver, database)

    apply_schema(driver, database)
    apply_schema(driver, database)

    assert existing_schema(driver, database) == before


@pytest.mark.parametrize(("label", "prop"), TEST_LABEL_PROPERTIES)
def test_duplicates_are_rejected(
    driver: Driver, database: str, marker: str, label: str, prop: str
) -> None:
    create = f"CREATE (:{label} {{{prop}: $marker, schema_test: $marker}})"
    driver.execute_query(create, marker=marker, database_=database)

    with pytest.raises(ConstraintError):
        driver.execute_query(create, marker=marker, database_=database)


def test_merge_does_not_duplicate_classes(driver: Driver, database: str, marker: str) -> None:
    for _ in range(3):
        driver.execute_query(
            "MERGE (c:ObjectClass {name: $marker}) SET c.schema_test = $marker",
            marker=marker,
            database_=database,
        )

    records, _, _ = driver.execute_query(
        "MATCH (c:ObjectClass {name: $marker}) RETURN count(c) AS n",
        marker=marker,
        database_=database,
    )
    assert records[0]["n"] == 1
