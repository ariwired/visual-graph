// Retrieve all objects detected in the latest completed run of an image.
// Params: $image_id
MATCH (:Image {id: $image_id})-[:HAS_RUN]->(run:InferenceRun {status: 'completed'})
WITH run ORDER BY run.created_at DESC LIMIT 1
MATCH (run)-[:DETECTED]->(o:ObjectInstance)-[:INSTANCE_OF]->(c:ObjectClass)
RETURN run.id AS run_id, o.id AS object_id, c.name AS class
ORDER BY object_id
