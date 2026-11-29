"""Load the manually created sample scene graph into Neo4j.

``python -m visual_graph.graph.seed`` applies the schema and loads the scene;
``--remove`` deletes it again. Both are idempotent and touch only the sample data.
"""

import argparse
from importlib import resources

from neo4j import Driver, ManagedTransaction

from visual_graph.config import get_settings
from visual_graph.graph.connection import create_driver, verify_connection
from visual_graph.graph.schema import apply_schema, parse_statements

SAMPLE_IMAGE_ID = "sample-street-1"
SAMPLE_RUN_IDS = ("sample-run-1", "sample-run-2")
SAMPLE_MODEL_WEIGHTS_ID = "manual-annotation"

_REMOVE_SAMPLE_SCENE = """
MATCH (img:Image {id: $image_id})
OPTIONAL MATCH (img)-[:HAS_RUN]->(run:InferenceRun)
OPTIONAL MATCH (run)-[:DETECTED]->(inst:ObjectInstance)
DETACH DELETE inst, run, img
WITH count(*) AS deleted_rows
MATCH (model:ModelArtifact {weights_id: $weights_id})
WHERE NOT (model)<-[:USED_MODEL]-()
DELETE model
"""


def sample_scene_statements() -> list[str]:
    text = (
        resources.files("visual_graph.graph")
        .joinpath("cypher/seed_sample_scene.cypher")
        .read_text(encoding="utf-8")
    )
    return parse_statements(text)


def _run_all(tx: ManagedTransaction, statements: list[str]) -> None:
    for statement in statements:
        tx.run(statement).consume()


def seed_sample_scene(driver: Driver, database: str | None = None) -> None:
    """Create the schema (if needed) and the sample scene in one transaction."""
    apply_schema(driver, database)
    statements = sample_scene_statements()
    with driver.session(database=database) as session:
        session.execute_write(_run_all, statements)


def remove_sample_scene(driver: Driver, database: str | None = None) -> None:
    """Delete the sample image, its runs and instances. Shared ObjectClass nodes are kept."""
    with driver.session(database=database) as session:
        session.execute_write(
            lambda tx: tx.run(
                _REMOVE_SAMPLE_SCENE,
                image_id=SAMPLE_IMAGE_ID,
                weights_id=SAMPLE_MODEL_WEIGHTS_ID,
            ).consume()
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Load or remove the sample scene graph.")
    parser.add_argument("--remove", action="store_true", help="delete the sample scene")
    args = parser.parse_args()

    settings = get_settings()
    driver = create_driver(settings)
    try:
        verify_connection(driver, settings.neo4j_database)
        if args.remove:
            remove_sample_scene(driver, settings.neo4j_database)
            print(f"Sample scene '{SAMPLE_IMAGE_ID}' removed.")
            return
        seed_sample_scene(driver, settings.neo4j_database)
    finally:
        driver.close()
    print(f"Sample scene '{SAMPLE_IMAGE_ID}' loaded. Inspect it in Neo4j Browser with:")
    print(f"MATCH p=(:Image {{id: '{SAMPLE_IMAGE_ID}'}})-[*1..3]->() RETURN p")


if __name__ == "__main__":
    main()
