// Retrieve objects near another object (NEAR is symmetric: match without direction).
// An instance belongs to exactly one run, so the result never crosses runs.
// Params: $object_id
MATCH (:ObjectInstance {id: $object_id})-[:NEAR]-(other:ObjectInstance)
      -[:INSTANCE_OF]->(c:ObjectClass)
RETURN DISTINCT other.id AS object_id, c.name AS class
ORDER BY object_id
