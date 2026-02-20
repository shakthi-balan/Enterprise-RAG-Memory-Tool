"""Chroma vector store — local dev fallback using ChromaDB persistent client."""

import asyncio

from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.vector_store.base import VectorStore

logger = get_logger(__name__)

_COLLECTION_NAME = "enterprise_memory"


class ChromaStore(VectorStore):
    def __init__(self, persist_dir: str | None = None):
        import chromadb

        dir_ = persist_dir or settings.CHROMA_PERSIST_DIR
        self._client = chromadb.PersistentClient(path=dir_)
        self._collection = self._client.get_or_create_collection(
            name=_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    async def index(self, chunks: list[dict]) -> None:
        """Upsert embeddings and metadata into Chroma collection."""
        if not chunks:
            return
        ids = [c["id"] for c in chunks]
        embeddings = [c["embedding"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        # Store a short document string for human inspection
        documents = [str(c["metadata"].get("content", ""))[:500] for c in chunks]

        await asyncio.to_thread(
            self._collection.upsert,
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents,
        )

    async def search(
        self, query_embedding: list[float], top_k: int = 10
    ) -> list[dict]:
        """Query collection and return top_k results with metadata."""
        results = await asyncio.to_thread(
            self._collection.query,
            query_embeddings=[query_embedding],
            n_results=top_k,
        )
        items = []
        for i, id_ in enumerate(results["ids"][0]):
            raw_distance = results["distances"][0][i] if results.get("distances") else None
            # Chroma cosine space returns distance ∈ [0, 1] where 0 = identical.
            # Convert to similarity so callers get a consistent higher-is-better score.
            similarity = (1.0 - raw_distance) if raw_distance is not None else None
            items.append(
                {
                    "id": id_,
                    "score": similarity,
                    "metadata": results["metadatas"][0][i],
                }
            )
        return items

    async def delete(self, document_id: str) -> None:
        """Delete all vectors for a document from the collection."""
        await asyncio.to_thread(
            self._collection.delete,
            where={"document_id": document_id},
        )

    async def count(self) -> int:
        return await asyncio.to_thread(self._collection.count)

    async def health_check(self) -> dict:
        try:
            count = await self.count()
            return {"status": "connected", "vector_count": count}
        except Exception as e:
            return {"status": "disconnected", "error": str(e)}
