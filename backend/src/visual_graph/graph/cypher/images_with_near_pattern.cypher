// Retrieve images where an object of class $class_a is NEAR an object of class $class_b.
// Params: $class_a, $class_b
// Why a graph: this requires a relationship between two specific instances of the same
// run. Plain co-occurrence of the classes (images_with_two_classes) cannot express it.
MATCH (img:Image)-[:HAS_RUN]->(run:InferenceRun)
MATCH (run)-[:DETECTED]->(a:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass {name: $class_a})
MATCH (run)-[:DETECTED]->(b:ObjectInstance)-[:INSTANCE_OF]->(:ObjectClass {name: $class_b})
MATCH (a)-[:NEAR]-(b)
RETURN DISTINCT img.id AS image_id
ORDER BY image_id
