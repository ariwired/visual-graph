// Retrieve images where an object of class $class_a is RIGHT_OF an object of class $class_b.
// RIGHT_OF is not stored: "a RIGHT_OF b" is answered as "b LEFT_OF a" (reversed direction).
// Params: $class_a, $class_b
MATCH (img:Image)-[:HAS_RUN]->(run:InferenceRun)
MATCH (run)-[:DETECTED]->(a:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass {name: $class_a})
MATCH (run)-[:DETECTED]->(b:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass {name: $class_b})
MATCH (b)-[:LEFT_OF]->(a)
RETURN DISTINCT img.id AS image_id
ORDER BY image_id
