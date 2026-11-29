"""``python -m visual_graph.graph`` applies the database schema."""

from visual_graph.config import get_settings
from visual_graph.graph.connection import create_driver, verify_connection
from visual_graph.graph.schema import apply_schema


def main() -> None:
    settings = get_settings()
    driver = create_driver(settings)
    try:
        verify_connection(driver, settings.neo4j_database)
        apply_schema(driver, settings.neo4j_database)
    finally:
        driver.close()
    print("Neo4j schema applied.")


if __name__ == "__main__":
    main()
