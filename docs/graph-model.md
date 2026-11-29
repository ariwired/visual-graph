# Property graph model

This is the model defined in the technical report (`docs/document/main.tex`,
"Modelo de dados em grafo"). It is independent of the computer-vision pipeline:
it only needs an image, the runs that analysed it, the detected objects with
bounding boxes, and their classes.

```text
(:Image)-[:HAS_RUN]->(:InferenceRun)-[:DETECTED]->(:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass)
(:InferenceRun)-[:USED_MODEL]->(:ModelArtifact)
(:ObjectInstance)-[:LEFT_OF|ABOVE|NEAR|OVERLAPS|CONTAINS]->(:ObjectInstance)
```

An image can be analysed several times (another detector, another threshold).
Each analysis is an `InferenceRun`; its instances and relationships belong to that
run only, so runs never mix.

## Nodes

### `Image`

A physical image, identified by the SHA-256 of its bytes. The bytes themselves are
stored outside the database (ADR-002).

| Property | Type | Notes |
|---|---|---|
| `id` | string (UUID) | Unique |
| `sha256` | string | Unique, 64 lowercase hex characters (deduplication) |
| `storage_key` | string | Server-generated location of the file |
| `filename_original` | string | Sanitized, metadata only |
| `media_type` | string | e.g. `image/jpeg` |
| `width`, `height` | integer | Pixels |
| `created_at` | datetime | Ingestion time |

### `InferenceRun`

| Property | Type | Notes |
|---|---|---|
| `id` | string (UUID) | Unique |
| `created_at` | datetime | |
| `detector_name`, `detector_version`, `weights_id` | string | What produced the detections |
| `confidence_threshold` | float in [0, 1] | Detections below it were discarded |
| `relation_rules_version` | string | Version of the geometric rules |
| `duration_ms` | integer | |
| `detection_count`, `relation_count` | integer | Must match the stored data |
| `status` | string | `running`, `completed` or `failed` |
| `error` | string or null | Set when `status = failed` |

### `ObjectInstance`

One concrete detected object in one run. Two people in the same photo are two
instances; the same person detected by two runs is also two instances.

| Property | Type | Notes |
|---|---|---|
| `id` | string (UUID) | Unique |
| `x1`, `y1`, `x2`, `y2` | float | Bounding box, image coordinates (origin top-left, `y` grows downward) |
| `cx`, `cy`, `width`, `height` | float | Derived from the box, stored to simplify queries |
| `confidence` | float in [0, 1] | Indexed |

### `ObjectClass`

A category such as `person` or `dog`, shared by all instances of every run.

| Property | Type | Notes |
|---|---|---|
| `name` | string | Unique natural key; always created with `MERGE` |
| `source` | string | Taxonomy, e.g. `coco` |
| `external_id` | integer or null | Class id in that taxonomy |

### `ModelArtifact`

| Property | Type | Notes |
|---|---|---|
| `weights_id` | string | Unique, e.g. SHA-256 of the weights file |
| `name`, `version`, `framework`, `license` | string | |

## Relationships

| Type | Direction | Properties | Meaning |
|---|---|---|---|
| `HAS_RUN` | `Image → InferenceRun` | | The image was analysed by the run |
| `USED_MODEL` | `InferenceRun → ModelArtifact` | | Weights used by the run |
| `DETECTED` | `InferenceRun → ObjectInstance` | | The run produced the instance (exactly one run per instance) |
| `INSTANCE_OF` | `ObjectInstance → ObjectClass` | | Category (exactly one per instance) |
| `LEFT_OF` | `A → B` | `score`, `rule_version` | A is left of B |
| `ABOVE` | `A → B` | `score`, `rule_version` | A is above B |
| `NEAR` | `A → B` | `distance_norm`, `rule_version` | Symmetric: stored once, from the smaller id; query without direction |
| `OVERLAPS` | `A → B` | `iou`, `rule_version` | Symmetric: stored once, from the smaller id; query without direction |
| `CONTAINS` | `A → B` | `ratio`, `rule_version` | A's box contains B's box (spatial containment between instances) |

Rules:

- Spatial relationships connect **instances of the same run**, never classes,
  images or instances of different runs.
- Only canonical directional types are stored. `RIGHT_OF` and `BELOW` are answered
  by reversing the direction: `a RIGHT_OF b` is `(b)-[:LEFT_OF]->(a)`, and
  `a BELOW b` is `(b)-[:ABOVE]->(a)`.
- `CONTAINS` is reserved for spatial containment between instances; an image does
  not "contain" instances in this model.
- The relationship properties keep the measure used to decide the relationship, so
  results can be audited and re-ranked. The rules themselves are specified in the
  technical report ("Regras geométricas do MVP").

## Schema

Defined in `backend/src/visual_graph/graph/cypher/schema.cypher` and applied
idempotently by `python -m visual_graph.graph` (and by the seed command):

| Name | Kind | On |
|---|---|---|
| `image_id_unique` | uniqueness | `Image.id` |
| `image_sha256_unique` | uniqueness | `Image.sha256` |
| `inference_run_id_unique` | uniqueness | `InferenceRun.id` |
| `object_instance_id_unique` | uniqueness | `ObjectInstance.id` |
| `object_class_name_unique` | uniqueness | `ObjectClass.name` |
| `model_artifact_weights_unique` | uniqueness | `ModelArtifact.weights_id` |
| `object_instance_confidence` | range index | `ObjectInstance.confidence` |

Property existence constraints require Enterprise Edition, so required properties
are enforced by the domain model in the backend.

Databases created with the earlier model (labels `Class`, `IS_A`, and the
`class_name_unique` / `image_uri` schema) should be reset: the old constraint and
index are not removed automatically.

## Sample scene

`backend/src/visual_graph/graph/cypher/seed_sample_scene.cypher` holds a hand-made
street scene (person, dog, bicycle, two chairs) on a 1280×720 image, analysed by
two runs:

- `sample-run-1` (threshold 0.40) detects all five objects: 19 relationships;
- `sample-run-2` (threshold 0.50) misses the two chairs: 7 relationships.

The relationships were generated from the boxes with the report's rules and
default thresholds, so they can be checked against the spatial engine.

```bash
cd backend
uv run python -m visual_graph.graph.seed            # load (idempotent)
uv run python -m visual_graph.graph.seed --remove   # delete the sample scene only
```

## Example queries

Images with a person `NEAR` a dog in the same run:

```cypher
MATCH (img:Image)-[:HAS_RUN]->(run:InferenceRun)
MATCH (run)-[:DETECTED]->(p)-[:INSTANCE_OF]->(:ObjectClass {name: 'person'})
MATCH (run)-[:DETECTED]->(d)-[:INSTANCE_OF]->(:ObjectClass {name: 'dog'})
MATCH (p)-[:NEAR]-(d)
RETURN DISTINCT img.id
```

Images with a bicycle `RIGHT_OF` a person (stored as `LEFT_OF`, read in reverse):

```cypher
MATCH (img:Image)-[:HAS_RUN]->(run:InferenceRun)
MATCH (run)-[:DETECTED]->(b)-[:INSTANCE_OF]->(:ObjectClass {name: 'bicycle'})
MATCH (run)-[:DETECTED]->(p)-[:INSTANCE_OF]->(:ObjectClass {name: 'person'})
MATCH (p)-[:LEFT_OF]->(b)
RETURN DISTINCT img.id
```

The saved queries used by the backend are in `backend/src/visual_graph/graph/cypher/`.
