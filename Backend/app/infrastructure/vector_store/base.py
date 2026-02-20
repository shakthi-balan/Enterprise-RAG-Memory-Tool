"""Vector Store abstract base class and factory."""

from abc import ABC, abstractmethod


class VectorStore(ABC):

    @abstractmethod
    async def index(self, chunks: list[dict]) -> None:
        """Store chunk embeddings in the vector DB.

        Each chunk dict: { id, embedding: list[float], metadata: dict }
        Metadata should include: document_id, chunk_index, page_number, content (truncated).
        """

    @abstractmethod
    async def search(self, query_embedding: list[float], top_k: int = 10) -> list[dict]:
        """Search for similar vectors.

        Returns: [{ id, score, metadata }] sorted by descending similarity.
        """

    @abstractmethod
    async def delete(self, document_id: str) -> None:
        """Delete all vectors associated with a document_id."""

    @abstractmethod
    async def count(self) -> int:
        """Return the total number of vectors stored."""

    @abstractmethod
    async def health_check(self) -> dict:
        """Return { status: 'connected' | 'disconnected', vector_count: int }"""


def get_vector_store(provider: str | None = None) -> VectorStore:
    """Factory — returns the configured vector store backend."""
    from app.core.config import settings

    provider = provider or settings.VECTOR_STORE_PROVIDER
    if provider == "chroma":
        from app.infrastructure.vector_store.chroma_store import ChromaStore

        return ChromaStore()
    if provider == "pinecone":
        from app.infrastructure.vector_store.pinecone_store import PineconeStore

        return PineconeStore()
    # TODO (future): "pgvector" -> PgVectorStore, "weaviate" -> WeaviateStore
    raise ValueError(f"Unknown vector store provider: {provider}")
