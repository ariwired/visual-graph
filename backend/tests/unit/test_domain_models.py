import subprocess
import sys
from datetime import UTC, datetime

import pytest

from visual_graph.domain import (
    Detection,
    Image,
    InferenceRun,
    ModelArtifact,
    ObjectInstance,
    Relation,
    RunStatus,
    new_id,
)
from visual_graph.spatial import BoundingBox, RelationType

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
SHA = "a" * 64
BOX = BoundingBox(10, 20, 110, 220)
MODEL = ModelArtifact("yolo11n", "11.0.0", "w" * 64, "ultralytics", "AGPL-3.0")


def make_image(**overrides: object) -> Image:
    fields: dict[str, object] = {
        "id": new_id(),
        "sha256": SHA,
        "storage_key": "ab/abc.jpg",
        "media_type": "image/jpeg",
        "width": 640,
        "height": 480,
        "created_at": NOW,
    }
    fields.update(overrides)
    return Image(**fields)  # type: ignore[arg-type]


def make_run(**overrides: object) -> InferenceRun:
    fields: dict[str, object] = {
        "id": new_id(),
        "image_id": new_id(),
        "created_at": NOW,
        "model": MODEL,
        "confidence_threshold": 0.4,
        "relation_rules_version": "geom-1",
        "status": RunStatus.COMPLETED,
    }
    fields.update(overrides)
    return InferenceRun(**fields)  # type: ignore[arg-type]


def test_new_id_is_unique_uuid_string() -> None:
    first, second = new_id(), new_id()

    assert first != second
    assert len(first) == 36


def test_valid_image() -> None:
    image = make_image(filename_original="dog.jpg")

    assert image.width == 640
    assert image.filename_original == "dog.jpg"


@pytest.mark.parametrize(
    "overrides",
    [
        {"sha256": "A" * 64},
        {"sha256": "a" * 63},
        {"sha256": "g" * 64},
        {"width": 0},
        {"height": -1},
        {"storage_key": ""},
        {"created_at": datetime(2026, 11, 29)},
    ],
)
def test_invalid_image(overrides: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        make_image(**overrides)


@pytest.mark.parametrize("confidence", [-0.01, 1.01])
def test_detection_rejects_confidence_out_of_range(confidence: float) -> None:
    with pytest.raises(ValueError):
        Detection("person", confidence, BOX)


def test_detection_rejects_blank_class() -> None:
    with pytest.raises(ValueError):
        Detection("  ", 0.9, BOX)


def test_instance_from_detection_keeps_fields_and_assigns_id() -> None:
    detection = Detection("dog", 0.87, BOX, class_id=16)

    instance = ObjectInstance.from_detection(detection)

    assert instance.class_name == "dog"
    assert instance.confidence == 0.87
    assert instance.bbox == BOX
    assert instance.class_id == 16
    assert instance.id


def test_instance_from_detection_accepts_explicit_id() -> None:
    instance = ObjectInstance.from_detection(Detection("dog", 0.5, BOX), instance_id="fixed")

    assert instance.id == "fixed"


def test_valid_run_defaults() -> None:
    run = make_run()

    assert run.detection_count == 0
    assert run.relation_count == 0
    assert run.error is None
    assert dict(run.relation_config) == {}


@pytest.mark.parametrize(
    "overrides",
    [
        {"confidence_threshold": 1.2},
        {"duration_ms": -1},
        {"detection_count": -1},
        {"relation_count": -3},
        {"created_at": datetime(2026, 11, 29)},
        {"status": RunStatus.FAILED},
    ],
)
def test_invalid_run(overrides: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        make_run(**overrides)


def test_failed_run_with_error_is_valid() -> None:
    run = make_run(status=RunStatus.FAILED, error="detector crashed")

    assert run.status is RunStatus.FAILED


def test_model_artifact_requires_weights_id() -> None:
    with pytest.raises(ValueError):
        ModelArtifact("yolo11n", "11.0.0", "", "ultralytics", "AGPL-3.0")


def test_relation_from_type_name() -> None:
    relation = Relation.parse("a", "NEAR", "b", {"distance_norm": 0.11}, "report-geom-1")

    assert relation.type is RelationType.NEAR
    assert relation.measures == {"distance_norm": 0.11}
    assert relation.rule_version == "report-geom-1"


@pytest.mark.parametrize("type_name", ["HOLDING", "near", ""])
def test_relation_rejects_unsupported_type(type_name: str) -> None:
    with pytest.raises(ValueError, match="unsupported relation type"):
        Relation.parse("a", type_name, "b")


def test_relation_rejects_raw_string_type() -> None:
    with pytest.raises(ValueError, match="unsupported relation type"):
        Relation("a", "NEAR", "b")  # type: ignore[arg-type]


@pytest.mark.parametrize(("source", "target"), [("a", "a"), ("", "b"), ("a", "")])
def test_relation_rejects_invalid_ends(source: str, target: str) -> None:
    with pytest.raises(ValueError):
        Relation(source, RelationType.LEFT_OF, target)


def test_domain_does_not_import_infrastructure() -> None:
    """The domain must stay free of Neo4j, PyTorch and FastAPI (issue #19)."""
    code = (
        "import sys, visual_graph.domain; "
        "bad = {'neo4j', 'torch', 'fastapi', 'ultralytics'} & set(sys.modules); "
        "print(','.join(sorted(bad)))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )

    assert result.stdout.strip() == ""
