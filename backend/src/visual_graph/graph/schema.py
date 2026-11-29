"""Idempotent Neo4j schema: constraints and indexes.

The statements live in ``cypher/schema.cypher`` (shipped with the package). Every
statement uses ``IF NOT EXISTS``, so ``apply_schema`` can run any number of times.
"""

from __future__ import annotations

import re
from importlib import resources

from neo4j import Driver

SCHEMA_RESOURCE = "cypher/schema.cypher"

_NAME_RE = re.compile(r"^CREATE (CONSTRAINT|INDEX) (\w+) ")


def parse_statements(text: str) -> list[str]:
    """Split a Cypher script into statements.

    Lines starting with ``//`` are comments. Statements are separated by ``;`` and
    returned on one line, without the separator; blank statements are dropped.
    """
    lines = [line for line in text.splitlines() if not line.lstrip().startswith("//")]
    statements = (" ".join(chunk.split()) for chunk in "\n".join(lines).split(";"))
    return [statement for statement in statements if statement]


def _load_statements() -> tuple[str, ...]:
    text = (
        resources.files("visual_graph.graph").joinpath(SCHEMA_RESOURCE).read_text(encoding="utf-8")
    )
    return tuple(parse_statements(text))


def _names(kind: str) -> frozenset[str]:
    names = set()
    for statement in SCHEMA_STATEMENTS:
        match = _NAME_RE.match(statement)
        if match is None:
            raise ValueError(f"schema statement must be a named CREATE: {statement!r}")
        if match.group(1) == kind:
            names.add(match.group(2))
    return frozenset(names)


SCHEMA_STATEMENTS: tuple[str, ...] = _load_statements()
EXPECTED_CONSTRAINTS: frozenset[str] = _names("CONSTRAINT")
EXPECTED_INDEXES: frozenset[str] = _names("INDEX")


def apply_schema(driver: Driver, database: str | None = None) -> None:
    """Create every constraint and index, then wait until indexes are online.

    Schema commands must run in auto-commit transactions, hence ``session.run``.
    """
    with driver.session(database=database) as session:
        for statement in SCHEMA_STATEMENTS:
            session.run(statement).consume()
        session.run("CALL db.awaitIndexes(60)").consume()


def existing_schema(driver: Driver, database: str | None = None) -> tuple[set[str], set[str]]:
    """Return ``(constraint names, index names)`` currently in the database."""
    with driver.session(database=database) as session:
        constraints = {r["name"] for r in session.run("SHOW CONSTRAINTS YIELD name")}
        indexes = {r["name"] for r in session.run("SHOW INDEXES YIELD name")}
    return constraints, indexes
