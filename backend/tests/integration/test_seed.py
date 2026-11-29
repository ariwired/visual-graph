from typing import Any

import pytest
from neo4j import Driver

from visual_graph.graph.seed import (
    SAMPLE_IMAGE_ID,
    SAMPLE_RUN_IDS,
    remove_sample_scene,
    seed_sample_scene,
)

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("sample_scene")]

SPATIAL = "LEFT_OF|ABOVE|NEAR|OVERLAPS|CONTAINS"
MEASURE = {
    "LEFT_OF": "score",
    "ABOVE": "score",
    "NEAR": "distance_norm",
    "OVERLAPS": "iou",
    "CONTAINS": "ratio",
}


def scalar(driver: Driver, database: str, query: str, **params: Any) -> int:
    records, _, _ = driver.execute_query(
        query, image_id=SAMPLE_IMAGE_ID, database_=database, **params
    )
    return int(records[0][0])


def sample_counts(driver: Driver, database: str) -> tuple[int, int]:
    """(nodes, relationships) reachable from the sample image, classes and model included."""
    records, _, _ = driver.execute_query(
        "MATCH p = (:Image {id: $image_id})-[*1..3]->() "
        "UNWIND nodes(p) AS n UNWIND relationships(p) AS r "
        "RETURN count(DISTINCT n) AS nodes, count(DISTINCT r) AS rels",
        image_id=SAMPLE_IMAGE_ID,
        database_=database,
    )
    return records[0]["nodes"], records[0]["rels"]


def test_graph_shape(driver: Driver, database: str) -> None:
    runs = scalar(
        driver, database, "MATCH (:Image {id: $image_id})-[:HAS_RUN]->(r) RETURN count(r)"
    )
    instances = scalar(
        driver,
        database,
        "MATCH (:Image {id: $image_id})-[:HAS_RUN]->()-[:DETECTED]->(o) RETURN count(o)",
    )
    models = scalar(
        driver,
        database,
        "MATCH (:Image {id: $image_id})-[:HAS_RUN]->()-[:USED_MODEL]->(m) RETURN count(DISTINCT m)",
    )
    assert (runs, instances, models) == (2, 8, 1)


def test_several_runs_of_the_same_image_coexist(driver: Driver, database: str) -> None:
    records, _, _ = driver.execute_query(
        "MATCH (:Image {id: $image_id})-[:HAS_RUN]->(run)-[:DETECTED]->(o) "
        "RETURN run.id AS run_id, run.confidence_threshold AS threshold, count(o) AS n "
        "ORDER BY run_id",
        image_id=SAMPLE_IMAGE_ID,
        database_=database,
    )
    assert [r.data() for r in records] == [
        {"run_id": SAMPLE_RUN_IDS[0], "threshold": 0.4, "n": 5},
        {"run_id": SAMPLE_RUN_IDS[1], "threshold": 0.5, "n": 3},
    ]


def test_seed_is_idempotent(driver: Driver, database: str) -> None:
    before = sample_counts(driver, database)

    seed_sample_scene(driver, database)

    assert sample_counts(driver, database) == before


def test_every_instance_has_one_class_and_one_run(driver: Driver, database: str) -> None:
    assert (
        scalar(
            driver,
            database,
            "MATCH (:Image {id: $image_id})-[:HAS_RUN]->()-[:DETECTED]->(o) "
            "WHERE COUNT { (o)-[:INSTANCE_OF]->(:ObjectClass) } <> 1 "
            "   OR COUNT { (:InferenceRun)-[:DETECTED]->(o) } <> 1 "
            "RETURN count(o)",
        )
        == 0
    )


def test_multiple_instances_of_same_class(driver: Driver, database: str) -> None:
    assert (
        scalar(
            driver,
            database,
            "MATCH (:InferenceRun {id: $run_id})-[:DETECTED]->(o)"
            "-[:INSTANCE_OF]->(:ObjectClass {name: 'chair'}) RETURN count(o)",
            run_id=SAMPLE_RUN_IDS[0],
        )
        == 2
    )


def test_no_spatial_relationship_crosses_runs(driver: Driver, database: str) -> None:
    assert (
        scalar(
            driver,
            database,
            f"MATCH (r1:InferenceRun)-[:DETECTED]->(a)-[:{SPATIAL}]-(b)<-[:DETECTED]-(r2) "
            "WHERE r1 <> r2 RETURN count(*)",
        )
        == 0
    )


def test_only_canonical_relationship_types_are_stored(driver: Driver, database: str) -> None:
    records, _, _ = driver.execute_query(
        "MATCH (:Image {id: $image_id})-[:HAS_RUN]->()-[:DETECTED]->(a)-[r]->(:ObjectInstance) "
        "RETURN DISTINCT type(r) AS t ORDER BY t",
        image_id=SAMPLE_IMAGE_ID,
        database_=database,
    )
    types = {r["t"] for r in records}
    assert types <= set(MEASURE)
    assert not types & {"RIGHT_OF", "BELOW"}


def test_relationships_carry_measure_and_rule_version(driver: Driver, database: str) -> None:
    records, _, _ = driver.execute_query(
        f"MATCH (:Image {{id: $image_id}})-[:HAS_RUN]->()-[:DETECTED]->()-[r:{SPATIAL}]->() "
        "RETURN type(r) AS t, properties(r) AS props",
        image_id=SAMPLE_IMAGE_ID,
        database_=database,
    )
    assert records
    for record in records:
        props = record["props"]
        assert isinstance(props[MEASURE[record["t"]]], float)
        assert props["rule_version"]


def test_run_counts_match_stored_data(driver: Driver, database: str) -> None:
    records, _, _ = driver.execute_query(
        "MATCH (:Image {id: $image_id})-[:HAS_RUN]->(run) "
        "RETURN run.detection_count = COUNT { (run)-[:DETECTED]->() } AS detections_ok, "
        f"run.relation_count = COUNT {{ (run)-[:DETECTED]->()-[:{SPATIAL}]->() }} "
        "AS relations_ok",
        image_id=SAMPLE_IMAGE_ID,
        database_=database,
    )
    assert all(r["detections_ok"] and r["relations_ok"] for r in records)


def test_remove_deletes_only_the_sample_scene(driver: Driver, database: str) -> None:
    remove_sample_scene(driver, database)
    try:
        assert sample_counts(driver, database) == (0, 0)
        assert (
            scalar(
                driver,
                database,
                "MATCH (o:ObjectInstance) WHERE o.id STARTS WITH 'sample-run-' RETURN count(o)",
            )
            == 0
        )
        # Shared classes stay: other images may use them.
        assert scalar(driver, database, "MATCH (c:ObjectClass {name: 'dog'}) RETURN count(c)") == 1
    finally:
        seed_sample_scene(driver, database)
