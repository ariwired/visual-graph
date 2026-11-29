// VisualGraph schema (technical report, "Constraints e índices").
// Applied idempotently by visual_graph.graph.schema.apply_schema and by
// `python -m visual_graph.graph`. Statements end with ';'. '//' starts a comment.
// Property existence constraints need Enterprise Edition, so required
// properties are enforced by the domain model instead.

CREATE CONSTRAINT image_id_unique IF NOT EXISTS
FOR (n:Image) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT image_sha256_unique IF NOT EXISTS
FOR (n:Image) REQUIRE n.sha256 IS UNIQUE;

CREATE CONSTRAINT inference_run_id_unique IF NOT EXISTS
FOR (n:InferenceRun) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT object_instance_id_unique IF NOT EXISTS
FOR (n:ObjectInstance) REQUIRE n.id IS UNIQUE;

// ObjectClass.name is the natural key; classes are always created with MERGE.
CREATE CONSTRAINT object_class_name_unique IF NOT EXISTS
FOR (n:ObjectClass) REQUIRE n.name IS UNIQUE;

CREATE CONSTRAINT model_artifact_weights_unique IF NOT EXISTS
FOR (n:ModelArtifact) REQUIRE n.weights_id IS UNIQUE;

// Supports min_detection_confidence filters in relational search.
CREATE INDEX object_instance_confidence IF NOT EXISTS
FOR (n:ObjectInstance) ON (n.confidence);
