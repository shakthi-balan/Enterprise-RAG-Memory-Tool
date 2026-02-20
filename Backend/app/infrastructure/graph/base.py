"""Graph Store Abstract Base Class

Pluggable interface for graph database backends.
Implementations: Neo4j, Neptune (future), Memgraph (future)
"""

from abc import ABC, abstractmethod

from app.core.logging import get_logger

logger = get_logger(__name__)


class GraphStore(ABC):

    @abstractmethod
    async def add_entity(self, entity: dict, document_id: str, chunk_id: str) -> str:
        """Add an entity node to the graph.

        entity: { text: str, type: str (person/org/date/concept/...), span: [start, end] }
        Returns: entity node ID
        """

    @abstractmethod
    async def add_relationship(
        self, source_id: str, target_id: str, rel_type: str, metadata: dict | None = None
    ) -> None:
        """Add a relationship between two entities.

        rel_type: CITES, REFERENCES, AUTHORED_BY, RELATES_TO, PRECEDES, CONFLICTS_WITH
        """

    @abstractmethod
    async def traverse(self, entity_text: str, depth: int = 2) -> list[dict]:
        """Find related entities and documents starting from an entity.

        Returns: [{ entity, relationship_type, connected_entity, document_ids }]
        """

    @abstractmethod
    async def search_entities(
        self, query: str, entity_type: str | None = None, limit: int = 20
    ) -> list[dict]:
        """Full-text search for entities matching query.

        Returns: [{ id, text, type, document_ids, relationship_count }]
        """

    @abstractmethod
    async def get_document_entities(self, document_id: str) -> list[dict]:
        """Get all entities extracted from a specific document."""

    @abstractmethod
    async def get_document_relationships(self, document_id: str) -> list[dict]:
        """Get all relationships involving entities from a specific document."""

    @abstractmethod
    async def delete_document_data(self, document_id: str) -> None:
        """Delete all entities and relationships associated with a document."""

    @abstractmethod
    async def health_check(self) -> dict:
        """Return { status, node_count, relationship_count }"""


def get_graph_store(provider: str | None = None) -> GraphStore:
    """Factory: returns the configured GraphStore implementation.

    Uses GRAPH_STORE_PROVIDER from settings unless overridden.
    Currently supported: "neo4j" (default).

    TODO (future): add "neptune", "memgraph" implementations.
    """
    from app.core.config import settings

    provider = provider or settings.GRAPH_STORE_PROVIDER

    if provider == "neo4j":
        from app.infrastructure.graph.neo4j_store import Neo4jStore

        return Neo4jStore()

    raise ValueError(f"Unsupported graph store provider: '{provider}'")
