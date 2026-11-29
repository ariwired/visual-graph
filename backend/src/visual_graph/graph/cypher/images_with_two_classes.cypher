// Retrieve images where one run detected both specified classes.
// Params: $class_a, $class_b
MATCH (img:Image)-[:HAS_RUN]->(run:InferenceRun)
MATCH (run)-[:DETECTED]->(:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass {name: $class_a})
MATCH (run)-[:DETECTED]->(:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass {name: $class_b})
RETURN DISTINCT img.id AS image_id
ORDER BY image_id
