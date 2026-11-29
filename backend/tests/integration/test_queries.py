import pytest
from neo4j import Driver

from visual_graph.graph.queries import run_query
from visual_graph.graph.seed import SAMPLE_IMAGE_ID, SAMPLE_RUN_IDS

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("sample_scene")]

RUN_1, RUN_2 = SAMPLE_RUN_IDS


def test_objects_in_image_uses_latest_run(driver: Driver, database: str) -> None:
    rows = run_query(driver, "objects_in_image", database, image_id=SAMPLE_IMAGE_ID)

    assert rows == [
        {"run_id": RUN_2, "object_id": f"{RUN_2}-bicycle-1", "class": "bicycle"},
        {"run_id": RUN_2, "object_id": f"{RUN_2}-dog-1", "class": "dog"},
        {"run_id": RUN_2, "object_id": f"{RUN_2}-person-1", "class": "person"},
    ]


def test_objects_by_class_returns_every_instance(driver: Driver, database: str) -> None:
    rows = run_query(driver, "objects_by_class", database, class_name="chair")

    assert [r["object_id"] for r in rows] == [f"{RUN_1}-chair-1", f"{RUN_1}-chair-2"]
    assert run_query(driver, "objects_by_class", database, class_name="cat") == []


def test_relationships_in_image(driver: Driver, database: str) -> None:
    rows = run_query(driver, "relationships_in_image", database, image_id=SAMPLE_IMAGE_ID)

    triples = {(r["source"], r["relationship"], r["target"]) for r in rows}
    assert {r["run_id"] for r in rows} == {RUN_2}
    assert triples == {
        (f"{RUN_2}-dog-1", "NEAR", f"{RUN_2}-person-1"),
        (f"{RUN_2}-person-1", "LEFT_OF", f"{RUN_2}-dog-1"),
        (f"{RUN_2}-person-1", "LEFT_OF", f"{RUN_2}-bicycle-1"),
        (f"{RUN_2}-dog-1", "LEFT_OF", f"{RUN_2}-bicycle-1"),
        (f"{RUN_2}-person-1", "ABOVE", f"{RUN_2}-dog-1"),
        (f"{RUN_2}-person-1", "ABOVE", f"{RUN_2}-bicycle-1"),
        (f"{RUN_2}-bicycle-1", "ABOVE", f"{RUN_2}-dog-1"),
    }


def test_objects_near_is_symmetric(driver: Driver, database: str) -> None:
    from_person = run_query(driver, "objects_near", database, object_id=f"{RUN_1}-person-1")
    from_dog = run_query(driver, "objects_near", database, object_id=f"{RUN_1}-dog-1")

    assert from_person == [{"object_id": f"{RUN_1}-dog-1", "class": "dog"}]
    assert from_dog == [{"object_id": f"{RUN_1}-person-1", "class": "person"}]


def test_images_with_two_classes(driver: Driver, database: str) -> None:
    rows = run_query(driver, "images_with_two_classes", database, class_a="person", class_b="dog")

    assert rows == [{"image_id": SAMPLE_IMAGE_ID}]
    assert (
        run_query(driver, "images_with_two_classes", database, class_a="person", class_b="cat")
        == []
    )


def test_spatial_pattern_queries(driver: Driver, database: str) -> None:
    def images(query: str, a: str, b: str) -> list[dict[str, str]]:
        return run_query(driver, query, database, class_a=a, class_b=b)

    sample = [{"image_id": SAMPLE_IMAGE_ID}]
    assert images("images_with_near_pattern", "person", "dog") == sample
    assert images("images_with_left_of_pattern", "person", "bicycle") == sample
    assert images("images_with_left_of_pattern", "bicycle", "person") == []


def test_right_of_is_answered_by_reversing_left_of(driver: Driver, database: str) -> None:
    def images(a: str, b: str) -> list[dict[str, str]]:
        return run_query(driver, "images_with_right_of_pattern", database, class_a=a, class_b=b)

    assert images("bicycle", "person") == [{"image_id": SAMPLE_IMAGE_ID}]
    assert images("person", "bicycle") == []


def test_graph_relationships_distinguish_what_class_cooccurrence_cannot(
    driver: Driver, database: str
) -> None:
    """A person and a chair appear in the same run, but they are not near each other.

    Class co-occurrence matches; the NEAR pattern correctly does not.
    """
    both = run_query(driver, "images_with_two_classes", database, class_a="person", class_b="chair")
    near = run_query(
        driver, "images_with_near_pattern", database, class_a="person", class_b="chair"
    )

    assert both == [{"image_id": SAMPLE_IMAGE_ID}]
    assert near == []
