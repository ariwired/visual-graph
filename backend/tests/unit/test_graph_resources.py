"""Checks on the Cypher resources shipped with the package (no database needed)."""

import re

import pytest

from visual_graph.graph.queries import load_query
from visual_graph.graph.schema import (
    EXPECTED_CONSTRAINTS,
    EXPECTED_INDEXES,
    SCHEMA_STATEMENTS,
    parse_statements,
)
from visual_graph.graph.seed import sample_scene_statements

QUERIES = [
    "images_with_left_of_pattern",
    "images_with_near_pattern",
    "images_with_right_of_pattern",
    "images_with_two_classes",
    "objects_by_class",
    "objects_in_image",
    "objects_near",
    "relationships_in_image",
]


def test_parse_statements_strips_comments_and_whitespace() -> None:
    script = """
    // a comment
    CREATE CONSTRAINT a IF NOT EXISTS
    FOR (n:A) REQUIRE n.id IS UNIQUE;

    // another; with a semicolon inside the comment
    CREATE INDEX b IF NOT EXISTS FOR (n:B) ON (n.x);
    """

    assert parse_statements(script) == [
        "CREATE CONSTRAINT a IF NOT EXISTS FOR (n:A) REQUIRE n.id IS UNIQUE",
        "CREATE INDEX b IF NOT EXISTS FOR (n:B) ON (n.x)",
    ]


def test_parse_statements_of_empty_script() -> None:
    assert parse_statements("// only comments\n\n") == []


def test_schema_matches_the_technical_report() -> None:
    assert EXPECTED_CONSTRAINTS == {
        "image_id_unique",
        "image_sha256_unique",
        "inference_run_id_unique",
        "object_instance_id_unique",
        "object_class_name_unique",
        "model_artifact_weights_unique",
    }
    assert EXPECTED_INDEXES == {"object_instance_confidence"}
    assert all("IF NOT EXISTS" in statement for statement in SCHEMA_STATEMENTS)


@pytest.mark.parametrize("name", QUERIES)
def test_saved_queries_use_the_report_model(name: str) -> None:
    query = load_query(name)

    assert ":ObjectInstance" in query
    assert not re.search(r":Class\b|:IS_A\b", query)
    assert "[:CONTAINS]->(o" not in query  # images no longer CONTAIN instances directly
    assert not re.search(r"\[:?\w*:(RIGHT_OF|BELOW)", query)


def test_seed_uses_the_report_model() -> None:
    statements = sample_scene_statements()
    seed = "\n".join(statements)

    assert len(statements) > 3
    assert not re.search(r":Class\b|:IS_A\b|:RIGHT_OF\b|:BELOW\b", seed)
    assert "[:HAS_RUN]" in seed and "[:DETECTED]" in seed and "[:INSTANCE_OF]" in seed
    assert "(img)-[:CONTAINS]" not in seed
