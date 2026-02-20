"""Neo4j Graph Store Implementation."""

from datetime import datetime, timezone

from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.graph.base import GraphStore

logger = get_logger(__name__)


class Neo4jStore(GraphStore):
    """Async Neo4j driver-backed graph store.

    Entity nodes are MERGE'd on (text, type) so the same real-world entity
    extracted from multiple documents or chunks maps to a single node.
    Document/chunk provenance is stored as node properties (first occurrence)
    and as a separate list of document_ids collected over time.

    Relationship types (uppercase): CITES, REFERENCES, AUTHORED_BY,
    RELATES_TO, PRECEDES, CONFLICTS_WITH.
    """

    def __init__(self):
        from neo4j import AsyncGraphDatabase

        self._driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )

    async def _ensure_indexes(self) -> None:
        """Create indexes/constraints on first use (idempotent)."""
        async with self._driver.session() as session:
            # Unique constraint deduplicates entities by (text, type)
            await session.run(
                "CREATE CONSTRAINT entity_text_type IF NOT EXISTS "
                "FOR (e:Entity) REQUIRE (e.text, e.type) IS UNIQUE"
            )
            await session.run(
                "CREATE INDEX entity_document_id IF NOT EXISTS "
                "FOR (e:Entity) ON (e.document_id)"
            )
            await session.run(
                "CREATE INDEX entity_type IF NOT EXISTS "
                "FOR (e:Entity) ON (e.type)"
            )

    async def add_entity(self, entity: dict, document_id: str, chunk_id: str) -> str:
        """MERGE entity node; return its text as the stable node key."""
        text = entity["text"]
        entity_type = entity.get("type", "concept").lower()
        now = datetime.now(timezone.utc).isoformat()

        async with self._driver.session() as session:
            result = await session.run(
                """
                MERGE (e:Entity {text: $text, type: $type})
                ON CREATE SET
                    e.document_id  = $document_id,
                    e.chunk_id     = $chunk_id,
                    e.created_at   = $now,
                    e.document_ids = [$document_id]
                ON MATCH SET
                    e.document_ids = CASE
                        WHEN $document_id IN e.document_ids THEN e.document_ids
                        ELSE e.document_ids + [$document_id]
                    END
                RETURN e.text AS node_id
                """,
                text=text,
                type=entity_type,
                document_id=document_id,
                chunk_id=chunk_id,
                now=now,
            )
            record = await result.single()
            return record["node_id"]

    async def add_relationship(
        self,
        source_id: str,
        target_id: str,
        rel_type: str,
        metadata: dict | None = None,
    ) -> None:
        """MERGE relationship between two entity nodes (identified by text)."""
        rel_type_safe = rel_type.upper().replace(" ", "_")
        props = metadata or {}

        async with self._driver.session() as session:
            await session.run(
                f"""
                MATCH (s:Entity {{text: $source_id}})
                MATCH (t:Entity {{text: $target_id}})
                MERGE (s)-[r:{rel_type_safe}]->(t)
                ON CREATE SET r += $props
                """,
                source_id=source_id,
                target_id=target_id,
                props=props,
            )

    async def traverse(self, entity_text: str, depth: int = 2) -> list[dict]:
        """Return connected entities within `depth` hops."""
        async with self._driver.session() as session:
            result = await session.run(
                """
                MATCH (start:Entity {text: $text})-[r*1..$depth]-(connected:Entity)
                RETURN
                    start.text        AS entity,
                    type(r[-1])       AS relationship_type,
                    connected.text    AS connected_entity,
                    connected.document_ids AS document_ids
                LIMIT 100
                """,
                text=entity_text,
                depth=depth,
            )
            return [dict(record) async for record in result]

    async def search_entities(
        self, query: str, entity_type: str | None = None, limit: int = 20
    ) -> list[dict]:
        """Substring search on entity text (case-insensitive)."""
        async with self._driver.session() as session:
            if entity_type:
                result = await session.run(
                    """
                    MATCH (e:Entity)
                    WHERE toLower(e.text) CONTAINS toLower($query)
                      AND e.type = $entity_type
                    RETURN e.text AS id, e.text AS text, e.type AS type,
                           e.document_ids AS document_ids
                    LIMIT $limit
                    """,
                    query=query,
                    entity_type=entity_type.lower(),
                    limit=limit,
                )
            else:
                result = await session.run(
                    """
                    MATCH (e:Entity)
                    WHERE toLower(e.text) CONTAINS toLower($query)
                    RETURN e.text AS id, e.text AS text, e.type AS type,
                           e.document_ids AS document_ids
                    LIMIT $limit
                    """,
                    query=query,
                    limit=limit,
                )
            return [dict(record) async for record in result]

    async def get_document_entities(self, document_id: str) -> list[dict]:
        """Return all Entity nodes linked to the given document."""
        async with self._driver.session() as session:
            result = await session.run(
                """
                MATCH (e:Entity)
                WHERE $document_id IN e.document_ids
                RETURN e.text AS text, e.type AS type,
                       e.document_ids AS document_ids,
                       e.chunk_id AS chunk_id
                ORDER BY e.type, e.text
                """,
                document_id=document_id,
            )
            return [dict(record) async for record in result]

    async def get_document_relationships(self, document_id: str) -> list[dict]:
        """Return all relationships where at least one endpoint belongs to the document."""
        async with self._driver.session() as session:
            result = await session.run(
                """
                MATCH (s:Entity)-[r]->(t:Entity)
                WHERE $document_id IN s.document_ids
                   OR $document_id IN t.document_ids
                RETURN s.text AS source, type(r) AS relationship_type,
                       t.text AS target
                """,
                document_id=document_id,
            )
            return [dict(record) async for record in result]

    async def delete_document_data(self, document_id: str) -> None:
        """DETACH DELETE all entities exclusively owned by this document.

        For entities shared across documents, only remove the document_id
        from their document_ids list.
        """
        async with self._driver.session() as session:
            # Remove document from shared entities' document_ids list
            await session.run(
                """
                MATCH (e:Entity)
                WHERE $document_id IN e.document_ids AND size(e.document_ids) > 1
                SET e.document_ids = [x IN e.document_ids WHERE x <> $document_id]
                """,
                document_id=document_id,
            )
            # Delete entities exclusively belonging to this document
            await session.run(
                """
                MATCH (e:Entity)
                WHERE $document_id IN e.document_ids AND size(e.document_ids) = 1
                DETACH DELETE e
                """,
                document_id=document_id,
            )

    async def health_check(self) -> dict:
        """Ping Neo4j and return node/relationship counts."""
        try:
            async with self._driver.session() as session:
                result = await session.run(
                    """
                    MATCH (n) WITH count(n) AS node_count
                    MATCH ()-[r]->() WITH node_count, count(r) AS rel_count
                    RETURN node_count, rel_count
                    """
                )
                record = await result.single()
                if record:
                    return {
                        "status": "connected",
                        "node_count": record["node_count"],
                        "relationship_count": record["rel_count"],
                    }
                return {"status": "connected", "node_count": 0, "relationship_count": 0}
        except Exception as e:
            return {"status": "disconnected", "error": str(e)}
