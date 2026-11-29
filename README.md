<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"> <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
<img src="https://img.shields.io/badge/Neo4j-4581C3?style=for-the-badge&logo=neo4j&logoColor=white" alt="Neo4j">
<img src="https://img.shields.io/badge/Cypher-018BFF?style=for-the-badge" alt="Cypher">
<img src="https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white" alt="PyTorch">
<img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white" alt="OpenCV">
<img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React">
<img src="https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript">
<img src="https://img.shields.io/badge/Cytoscape.js-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="Cytoscape.js">
<img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">

# VisualGraph

Graph-based visual search and scene exploration using computer vision and Neo4j.

## About

VisualGraph is a project for representing visual scenes as graphs. The initial idea is to detect objects in images, derive spatial relationships between them, and store this information in a Neo4j graph database.

For example, an image may be represented as:

```text
Image ── HAS_RUN ──→ InferenceRun
InferenceRun ── DETECTED ──→ Person, Dog, Bicycle   (each INSTANCE_OF an ObjectClass)

Person ── NEAR ── Dog
Person ── LEFT_OF ──→ Bicycle
```

This graph representation can then be explored and queried using Cypher.

## Initial Proposal

The first version of the project will focus on:

* object detection in images;
* extraction of bounding boxes and object classes;
* generation of spatial relationships between detected objects;
* representation of image scenes as property graphs;
* persistence and querying with Neo4j;
* visualization of the generated scene graph.

The initial relationships will be based on geometric information from bounding boxes:

```text
LEFT_OF    (RIGHT_OF is answered at query time by reversing LEFT_OF)
ABOVE      (BELOW is answered at query time by reversing ABOVE)
NEAR
OVERLAPS
CONTAINS
```

These are geometric relationships derived from box positions, not learned semantic
relationships such as "holding" or "riding". The full specification (rules, thresholds,
data model and API) is in the technical report at `docs/document/main.tex`.

Future versions may explore image embeddings, vector search, semantic relationships, and hybrid visual search.

## Local development

### Tests

```bash
cd backend
uv run pytest                 # unit and API tests, no database needed
uv run pytest -m integration  # integration tests, need the Neo4j container below
```

CI runs both suites on every pull request that touches the backend; the integration job
starts its own Neo4j service container. Wrong credentials and an unreachable database
fail fast with `AuthError` / `ServiceUnavailable` instead of hanging.

### Neo4j

Requirements: Docker with Compose, and [uv](https://docs.astral.sh/uv/) for the backend.

```bash
cp .env.example .env        # then set NEO4J_PASSWORD (.env is not versioned)
docker compose up -d --wait # starts Neo4j 2026.08.1 and waits until it is healthy
```

* Neo4j Browser: <http://localhost:7474> (Connect URL `bolt://localhost:7687`, user/password from `.env`)
* Data and logs are stored in `./neo4j/` (git-ignored). Stop with `docker compose down`;
  reset the database with `docker compose down` followed by deleting `./neo4j/data`.
* The password is only applied when the database is first created. After changing
  `NEO4J_PASSWORD`, reset the database (or change the password inside Neo4j).
* Data created by Neo4j 5.x or with the earlier graph model (`Class`, `IS_A`) should be
  reset before using this version.

Verify the backend can connect (needs the container running). Integration tests only
create and delete their own data, so they are safe to run against a development database:

```bash
cd backend
uv sync
uv run pytest -m integration
```

### Database schema

The graph model is documented in [docs/graph-model.md](docs/graph-model.md).
Constraints and indexes are created idempotently (safe to run repeatedly):

```bash
cd backend
uv run python -m visual_graph.graph
```

### Sample scene graph

Loads a small hand-made scene (person, dog, bicycle, two chairs) analysed by two runs,
and is idempotent:

```bash
cd backend
uv run python -m visual_graph.graph.seed            # load
uv run python -m visual_graph.graph.seed --remove   # delete the sample scene only
```

Then open <http://localhost:7474> and run:

```cypher
MATCH p=(:Image {id: "sample-street-1"})-[*1..3]->() RETURN p
```

The seed lives in `backend/src/visual_graph/graph/cypher/seed_sample_scene.cypher`.

### API

```bash
cd backend
uv run visual-graph         # http://127.0.0.1:8000, OpenAPI docs at /docs
```

* `GET /api/v1/health/live` — the process is up (never touches the database).
* `GET /api/v1/health/ready` — Neo4j is reachable and the schema is applied; `503` otherwise.

The API starts even when Neo4j is down or `NEO4J_PASSWORD` is missing: liveness stays
green and readiness reports the problem. The schema is applied at startup, or on the
first readiness check once Neo4j is back.

## License

This project is licensed under the MIT License.
