"""Pinecone vector store implementation."""

import asyncio

from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.vector_store.base import VectorStore

logger = get_logger(__name__)

_UPSERT_BATCH = 100  # Pinecone recommended upsert batch size


class PineconeStore(VectorStore):
    def __init__(self):
        from pinecone import Pinecone

        pc = Pinecone(api_key=settings.PINECONE_API_KEY)
        self._index = pc.Index(settings.PINECONE_INDEX_NAME)

    async def index(self, chunks: list[dict]) -> None:
        """Upsert vectors in batches of 100."""
        vectors = [
            {
                "id": c["id"],
                "values": c["embedding"],
                "metadata": {
                    k: (v if v is not None else "") for k, v in c["metadata"].items()
                },
            }
            for c in chunks
        ]
        for i in range(0, len(vectors), _UPSERT_BATCH):
            batch = vectors[i : i + _UPSERT_BATCH]
            await asyncio.to_thread(self._index.upsert, vectors=batch)

    async def search(
        self, query_embedding: list[float], top_k: int = 10
    ) -> list[dict]:
        results = await asyncio.to_thread(
            self._index.query,
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True,
        )
        return [
            {"id": m["id"], "score": m["score"], "metadata": m.get("metadata", {})}
            for m in results.matches
        ]

    async def delete(self, document_id: str) -> None:
        await asyncio.to_thread(
            self._index.delete,
            filter={"document_id": {"$eq": document_id}},
        )

    async def count(self) -> int:
        stats = await asyncio.to_thread(self._index.describe_index_stats)
        return stats.total_vector_count

    async def health_check(self) -> dict:
        try:
            stats = await asyncio.to_thread(self._index.describe_index_stats)
            return {"status": "connected", "vector_count": stats.total_vector_count}
        except Exception as e:
            return {"status": "disconnected", "error": str(e)}
