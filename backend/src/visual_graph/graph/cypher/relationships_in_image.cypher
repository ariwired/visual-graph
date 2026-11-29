// Retrieve the spatial relationships of the latest completed run of an image.
// Only canonical types are stored: RIGHT_OF and BELOW are read as reversed LEFT_OF/ABOVE.
// Params: $image_id
MATCH (:Image {id: $image_id})-[:HAS_RUN]->(run:InferenceRun {status: 'completed'})
WITH run ORDER BY run.created_at DESC LIMIT 1
MATCH (run)-[:DETECTED]->(a:ObjectInstance)
MATCH (a)-[r:LEFT_OF|ABOVE|NEAR|OVERLAPS|CONTAINS]->(b:ObjectInstance)
RETURN run.id AS run_id, a.id AS source, type(r) AS relationship, b.id AS target
ORDER BY source, relationship, target
