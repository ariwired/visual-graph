"""Domain entities of the scene graph (technical report, "Modelo de dados em grafo").

These are plain, immutable value objects. They know nothing about Neo4j, the
detector implementation or HTTP; persistence and API layers map them.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from visual_graph.spatial.bbox import BoundingBox
from visual_graph.spatial.relations import RelationType

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def new_id() -> str:
    """Opaque identifier used for every entity created by the system."""
    return str(uuid.uuid4())


def _require_aware(name: str, value: datetime) -> None:
    if value.tzinfo is None:
        raise ValueError(f"{name} must be timezone-aware")


def _require_confidence(value: float) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"confidence must be in [0, 1], got {value}")


class RunStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class Image:
    """A physical image, identified by the SHA-256 of its bytes."""

    id: str
    sha256: str
    storage_key: str
    media_type: str
    width: int
    height: int
    created_at: datetime
    filename_original: str | None = None

    def __post_init__(self) -> None:
        if not _SHA256_RE.fullmatch(self.sha256):
            raise ValueError("sha256 must be 64 lowercase hexadecimal characters")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("image width and height must be positive")
        if not self.storage_key:
            raise ValueError("storage_key must not be empty")
        _require_aware("created_at", self.created_at)


@dataclass(frozen=True, slots=True)
class ModelArtifact:
    """A concrete set of detector weights."""

    name: str
    version: str
    weights_id: str
    framework: str
    license: str

    def __post_init__(self) -> None:
        if not self.weights_id:
            raise ValueError("weights_id must not be empty")


@dataclass(frozen=True, slots=True)
class Detection:
    """Detector output for one object, before it becomes a persisted instance."""

    class_name: str
    confidence: float
    bbox: BoundingBox
    class_id: int | None = None

    def __post_init__(self) -> None:
        if not self.class_name.strip():
            raise ValueError("class_name must not be empty")
        _require_confidence(self.confidence)


@dataclass(frozen=True, slots=True)
class ObjectInstance:
    """A detection accepted into an inference run."""

    id: str
    class_name: str
    confidence: float
    bbox: BoundingBox
    class_id: int | None = None

    def __post_init__(self) -> None:
        if not self.class_name.strip():
            raise ValueError("class_name must not be empty")
        _require_confidence(self.confidence)

    @classmethod
    def from_detection(cls, detection: Detection, instance_id: str | None = None) -> ObjectInstance:
        return cls(
            id=instance_id or new_id(),
            class_name=detection.class_name,
            confidence=detection.confidence,
            bbox=detection.bbox,
            class_id=detection.class_id,
        )


@dataclass(frozen=True, slots=True)
class Relation:
    """A spatial relationship between two instances of the same run.

    ``measures`` holds the values used to decide the relationship (for example
    ``{"distance_norm": 0.11}``) and ``rule_version`` the rules that produced it.
    """

    source_id: str
    type: RelationType
    target_id: str
    measures: Mapping[str, float] = field(default_factory=dict)
    rule_version: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.type, RelationType):
            raise ValueError(f"unsupported relation type: {self.type!r}")
        if not self.source_id or not self.target_id:
            raise ValueError("relation ends must have ids")
        if self.source_id == self.target_id:
            raise ValueError("an object cannot be related to itself")

    @classmethod
    def parse(
        cls,
        source_id: str,
        type_name: str,
        target_id: str,
        measures: Mapping[str, float] | None = None,
        rule_version: str | None = None,
    ) -> Relation:
        """Build a relation from a type name, rejecting names outside ``RelationType``."""
        try:
            relation_type = RelationType(type_name)
        except ValueError:
            raise ValueError(f"unsupported relation type: {type_name!r}") from None
        return cls(source_id, relation_type, target_id, measures or {}, rule_version)


@dataclass(frozen=True, slots=True)
class InferenceRun:
    """One execution of detector + relation engine over an image."""

    id: str
    image_id: str
    created_at: datetime
    model: ModelArtifact
    confidence_threshold: float
    relation_rules_version: str
    status: RunStatus
    relation_config: Mapping[str, float] = field(default_factory=dict)
    duration_ms: int | None = None
    detection_count: int = 0
    relation_count: int = 0
    error: str | None = None

    def __post_init__(self) -> None:
        _require_aware("created_at", self.created_at)
        if not 0.0 <= self.confidence_threshold <= 1.0:
            raise ValueError("confidence_threshold must be in [0, 1]")
        if self.duration_ms is not None and self.duration_ms < 0:
            raise ValueError("duration_ms must not be negative")
        if self.detection_count < 0 or self.relation_count < 0:
            raise ValueError("counts must not be negative")
        if self.status is RunStatus.FAILED and not self.error:
            raise ValueError("a failed run must record an error")
