// Sample scene graph created manually (no computer vision involved).
// GENERATED from hand-placed boxes with the geometric rules of the technical report
// (W=1280, H=720, near=0.18, iou=0.1, direction margin=0.05,
// containment=0.9); edit the boxes, not the relations.
// Idempotent: every node and relationship is created with MERGE.
// Two runs of the same image coexist. Run 2 uses a higher confidence threshold,
// so the two chairs are not part of it. Statements end with ';'.

MERGE (img:Image {id: 'sample-street-1'})
SET img.sha256 = '67bc4b1fae60235306609d0c7e63ad9ed0923a035af70f4c114a4e1cd54567de',
    img.storage_key = 'samples/street.jpg', img.filename_original = 'street.jpg',
    img.media_type = 'image/jpeg', img.width = 1280, img.height = 720,
    img.created_at = datetime('2026-11-29T11:59:00Z')
MERGE (model:ModelArtifact {weights_id: 'manual-annotation'})
SET model.name = 'manual', model.version = '1', model.framework = 'none',
    model.license = 'n/a'
WITH 1 AS ignored
UNWIND ['bicycle', 'chair', 'dog', 'person'] AS class_name
MERGE (c:ObjectClass {name: class_name})
ON CREATE SET c.source = 'coco';

// ---- sample-run-1: threshold 0.4, 5 instances, 19 relations

MATCH (img:Image {id: 'sample-street-1'})
MATCH (model:ModelArtifact {weights_id: 'manual-annotation'})
MERGE (run:InferenceRun {id: 'sample-run-1'})
SET run.created_at = datetime('2026-11-29T12:00:00Z'), run.detector_name = 'manual',
    run.detector_version = '1', run.weights_id = 'manual-annotation',
    run.confidence_threshold = 0.4, run.relation_rules_version = 'report-geom-1',
    run.duration_ms = 0, run.detection_count = 5,
    run.relation_count = 19, run.status = 'completed'
MERGE (img)-[:HAS_RUN]->(run)
MERGE (run)-[:USED_MODEL]->(model);

MATCH (run:InferenceRun {id: 'sample-run-1'})
UNWIND [
  {id: 'sample-run-1-person-1', class_name: 'person', x1: 100.0, y1: 100.0, x2: 300.0, y2: 600.0, cx: 200.0, cy: 350.0, width: 200.0, height: 500.0, confidence: 0.93},
  {id: 'sample-run-1-dog-1', class_name: 'dog', x1: 320.0, y1: 450.0, x2: 420.0, y2: 600.0, cx: 370.0, cy: 525.0, width: 100.0, height: 150.0, confidence: 0.88},
  {id: 'sample-run-1-bicycle-1', class_name: 'bicycle', x1: 500.0, y1: 200.0, x2: 800.0, y2: 650.0, cx: 650.0, cy: 425.0, width: 300.0, height: 450.0, confidence: 0.76},
  {id: 'sample-run-1-chair-1', class_name: 'chair', x1: 900.0, y1: 300.0, x2: 1050.0, y2: 600.0, cx: 975.0, cy: 450.0, width: 150.0, height: 300.0, confidence: 0.45},
  {id: 'sample-run-1-chair-2', class_name: 'chair', x1: 1100.0, y1: 320.0, x2: 1230.0, y2: 600.0, cx: 1165.0, cy: 460.0, width: 130.0, height: 280.0, confidence: 0.42}
] AS row
MATCH (c:ObjectClass {name: row.class_name})
MERGE (o:ObjectInstance {id: row.id})
SET o.x1 = row.x1, o.y1 = row.y1, o.x2 = row.x2, o.y2 = row.y2,
    o.cx = row.cx, o.cy = row.cy, o.width = row.width, o.height = row.height,
    o.confidence = row.confidence
MERGE (run)-[:DETECTED]->(o)
MERGE (o)-[:INSTANCE_OF]->(c);

UNWIND [
  {a: 'sample-run-1-person-1', b: 'sample-run-1-dog-1', v: 0.1328},
  {a: 'sample-run-1-person-1', b: 'sample-run-1-bicycle-1', v: 0.3516},
  {a: 'sample-run-1-person-1', b: 'sample-run-1-chair-1', v: 0.6055},
  {a: 'sample-run-1-person-1', b: 'sample-run-1-chair-2', v: 0.7539},
  {a: 'sample-run-1-dog-1', b: 'sample-run-1-bicycle-1', v: 0.2188},
  {a: 'sample-run-1-dog-1', b: 'sample-run-1-chair-1', v: 0.4727},
  {a: 'sample-run-1-dog-1', b: 'sample-run-1-chair-2', v: 0.6211},
  {a: 'sample-run-1-bicycle-1', b: 'sample-run-1-chair-1', v: 0.2539},
  {a: 'sample-run-1-bicycle-1', b: 'sample-run-1-chair-2', v: 0.4023},
  {a: 'sample-run-1-chair-1', b: 'sample-run-1-chair-2', v: 0.1484}
] AS row
MATCH (a:ObjectInstance {id: row.a}), (b:ObjectInstance {id: row.b})
MERGE (a)-[r:LEFT_OF]->(b)
SET r.score = row.v, r.rule_version = 'report-geom-1';

UNWIND [
  {a: 'sample-run-1-person-1', b: 'sample-run-1-dog-1', v: 0.2431},
  {a: 'sample-run-1-person-1', b: 'sample-run-1-bicycle-1', v: 0.1042},
  {a: 'sample-run-1-person-1', b: 'sample-run-1-chair-1', v: 0.1389},
  {a: 'sample-run-1-person-1', b: 'sample-run-1-chair-2', v: 0.1528},
  {a: 'sample-run-1-bicycle-1', b: 'sample-run-1-dog-1', v: 0.1389},
  {a: 'sample-run-1-chair-1', b: 'sample-run-1-dog-1', v: 0.1042},
  {a: 'sample-run-1-chair-2', b: 'sample-run-1-dog-1', v: 0.0903}
] AS row
MATCH (a:ObjectInstance {id: row.a}), (b:ObjectInstance {id: row.b})
MERGE (a)-[r:ABOVE]->(b)
SET r.score = row.v, r.rule_version = 'report-geom-1';

UNWIND [
  {a: 'sample-run-1-dog-1', b: 'sample-run-1-person-1', v: 0.1661},
  {a: 'sample-run-1-chair-1', b: 'sample-run-1-chair-2', v: 0.1296}
] AS row
MATCH (a:ObjectInstance {id: row.a}), (b:ObjectInstance {id: row.b})
MERGE (a)-[r:NEAR]->(b)
SET r.distance_norm = row.v, r.rule_version = 'report-geom-1';

// ---- sample-run-2: threshold 0.5, 3 instances, 7 relations

MATCH (img:Image {id: 'sample-street-1'})
MATCH (model:ModelArtifact {weights_id: 'manual-annotation'})
MERGE (run:InferenceRun {id: 'sample-run-2'})
SET run.created_at = datetime('2026-11-29T12:05:00Z'), run.detector_name = 'manual',
    run.detector_version = '1', run.weights_id = 'manual-annotation',
    run.confidence_threshold = 0.5, run.relation_rules_version = 'report-geom-1',
    run.duration_ms = 0, run.detection_count = 3,
    run.relation_count = 7, run.status = 'completed'
MERGE (img)-[:HAS_RUN]->(run)
MERGE (run)-[:USED_MODEL]->(model);

MATCH (run:InferenceRun {id: 'sample-run-2'})
UNWIND [
  {id: 'sample-run-2-person-1', class_name: 'person', x1: 100.0, y1: 100.0, x2: 300.0, y2: 600.0, cx: 200.0, cy: 350.0, width: 200.0, height: 500.0, confidence: 0.93},
  {id: 'sample-run-2-dog-1', class_name: 'dog', x1: 320.0, y1: 450.0, x2: 420.0, y2: 600.0, cx: 370.0, cy: 525.0, width: 100.0, height: 150.0, confidence: 0.88},
  {id: 'sample-run-2-bicycle-1', class_name: 'bicycle', x1: 500.0, y1: 200.0, x2: 800.0, y2: 650.0, cx: 650.0, cy: 425.0, width: 300.0, height: 450.0, confidence: 0.76}
] AS row
MATCH (c:ObjectClass {name: row.class_name})
MERGE (o:ObjectInstance {id: row.id})
SET o.x1 = row.x1, o.y1 = row.y1, o.x2 = row.x2, o.y2 = row.y2,
    o.cx = row.cx, o.cy = row.cy, o.width = row.width, o.height = row.height,
    o.confidence = row.confidence
MERGE (run)-[:DETECTED]->(o)
MERGE (o)-[:INSTANCE_OF]->(c);

UNWIND [
  {a: 'sample-run-2-person-1', b: 'sample-run-2-dog-1', v: 0.1328},
  {a: 'sample-run-2-person-1', b: 'sample-run-2-bicycle-1', v: 0.3516},
  {a: 'sample-run-2-dog-1', b: 'sample-run-2-bicycle-1', v: 0.2188}
] AS row
MATCH (a:ObjectInstance {id: row.a}), (b:ObjectInstance {id: row.b})
MERGE (a)-[r:LEFT_OF]->(b)
SET r.score = row.v, r.rule_version = 'report-geom-1';

UNWIND [
  {a: 'sample-run-2-person-1', b: 'sample-run-2-dog-1', v: 0.2431},
  {a: 'sample-run-2-person-1', b: 'sample-run-2-bicycle-1', v: 0.1042},
  {a: 'sample-run-2-bicycle-1', b: 'sample-run-2-dog-1', v: 0.1389}
] AS row
MATCH (a:ObjectInstance {id: row.a}), (b:ObjectInstance {id: row.b})
MERGE (a)-[r:ABOVE]->(b)
SET r.score = row.v, r.rule_version = 'report-geom-1';

UNWIND [
  {a: 'sample-run-2-dog-1', b: 'sample-run-2-person-1', v: 0.1661}
] AS row
MATCH (a:ObjectInstance {id: row.a}), (b:ObjectInstance {id: row.b})
MERGE (a)-[r:NEAR]->(b)
SET r.distance_norm = row.v, r.rule_version = 'report-geom-1';
