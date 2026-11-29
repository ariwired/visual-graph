// Retrieve objects by class (across all images and runs).
// Params: $class_name
MATCH (img:Image)-[:HAS_RUN]->(run:InferenceRun)-[:DETECTED]->(o:ObjectInstance)
      -[:INSTANCE_OF]->(:ObjectClass {name: $class_name})
RETURN img.id AS image_id, run.id AS run_id, o.id AS object_id
ORDER BY image_id, run_id, object_id
