// Retrieve images where an object of class $class_a is LEFT_OF an object of class $class_b.
// Params: $class_a, $class_b
MATCH (img:Image)-[:HAS_RUN]->(run:InferenceRun)
MATCH (run)-[:DETECTED]->(a:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass {name: $class_a})
MATCH (run)-[:DETECTED]->(b:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass {name: $class_b})
MATCH (a)-[:LEFT_OF]->(b)
RETURN DISTINCT img.id AS image_id
ORDER BY image_id
