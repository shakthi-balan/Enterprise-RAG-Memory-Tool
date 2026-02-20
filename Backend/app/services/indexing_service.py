"""
Document Indexing Pipeline Service

Orchestrates the full indexing pipeline: parse → chunk → embed → graph extract
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.document_parsers.base import chunk_text, get_parser
from app.infrastructure.graph.base import get_graph_store
from app.infrastructure.llm.base import get_llm_provider
from app.infrastructure.vector_store.base import get_vector_store
from app.repositories.document_repository import DocumentRepository

logger = get_logger(__name__)


class IndexingService:
    def __init__(self, session: AsyncSession):
        self.repo = DocumentRepository(session)
        self.session = session

    async def process_document(self, document_id: str) -> None:
        """Parse, chunk, and store a document. Updates document status throughout.

        Phase 1 — Text extraction:
          fetch doc → set processing → parse → chunk → store chunks → set processed
          On failure: status = failed + error_message; returns immediately.

        Phase 2 — Embedding (independent):
          Called only after Phase 1 succeeds. Failures here do NOT revert
          the document status; chunk-level embedding_status tracks the result.
        """
        # ── Phase 1: Text extraction ────────────────────────────────────────
        try:
            doc = await self.repo.get_by_id(document_id)
            if not doc:
                logger.error("process_document: document %s not found", document_id)
                return

            await self.repo.update_status(document_id, "processing")
            await self.session.commit()

            parser = get_parser(doc.file_type)
            pages = parser.parse(doc.file_path)
            chunks = chunk_text(pages)

            if chunks:
                await self.repo.create_chunks(document_id, chunks)

            await self.repo.update_status(document_id, "processed")
            await self.session.commit()

            logger.info(
                "Processed document %s — %d chunk(s) created", document_id, len(chunks)
            )

        except Exception as e:
            logger.error("Failed to process document %s: %s", document_id, str(e))
            try:
                await self.repo.update_status(document_id, "failed", error_message=str(e))
                await self.session.commit()
            except Exception:
                pass  # DB may be unavailable; status update is best-effort
            return  # do not attempt embedding after a text-extraction failure

        # ── Phase 2: Embedding ──────────────────────────────────────────────
        await self.embed_document_chunks(document_id)

        # ── Phase 3: Graph Enrichment ───────────────────────────────────────
        await self.extract_graph_data(document_id)

    async def embed_document_chunks(self, document_id: str) -> None:
        """Embed all pending chunks and store vectors in the vector store.

        Processes in batches of EMBEDDING_BATCH_SIZE.
        Per-batch failures mark those chunks as 'failed' and continue with
        remaining batches — a single bad chunk won't block the rest.
        Skipped entirely if OPENAI_API_KEY is not configured.
        """
        if not settings.OPENAI_API_KEY:
            logger.warning(
                "OPENAI_API_KEY not configured; skipping embedding for document %s",
                document_id,
            )
            return

        chunks = await self.repo.get_chunks_by_document(document_id)
        pending = [c for c in chunks if c.embedding_status == "pending"]
        if not pending:
            logger.info(
                "embed_document_chunks: no pending chunks for document %s", document_id
            )
            return

        llm = get_llm_provider()
        store = get_vector_store()
        batch_size = settings.EMBEDDING_BATCH_SIZE

        for i in range(0, len(pending), batch_size):
            batch = pending[i : i + batch_size]
            chunk_ids = [c.id for c in batch]
            texts = [c.content for c in batch]

            try:
                embeddings = await llm.embed(texts)

                vector_docs = [
                    {
                        "id": c.id,
                        "embedding": emb,
                        "metadata": {
                            "document_id": document_id,
                            "chunk_index": c.chunk_index,
                            "page_number": c.page_number if c.page_number is not None else 0,
                            "content": c.content[:500],
                            **(c.chunk_metadata or {}),
                        },
                    }
                    for c, emb in zip(batch, embeddings)
                ]

                await store.index(vector_docs)
                await self.repo.update_chunks_embedding_status(chunk_ids, "completed")
                await self.session.commit()

                logger.info(
                    "Embedded batch %d-%d for document %s",
                    i,
                    i + len(batch),
                    document_id,
                )

            except Exception as e:
                logger.error(
                    "Failed to embed batch %d-%d for document %s: %s",
                    i,
                    i + len(batch),
                    document_id,
                    str(e),
                )
                try:
                    await self.repo.update_chunks_embedding_status(chunk_ids, "failed")
                    await self.session.commit()
                except Exception:
                    pass

    async def extract_graph_data(self, document_id: str) -> None:
        """Extract entities and relationships from all chunks and store in the graph.

        Phase 3 of the indexing pipeline (runs after embedding).
        Skipped entirely if OPENAI_API_KEY is not configured.
        Per-chunk failures are logged and skipped — a single bad chunk won't
        abort the whole document.  Graph DB unavailability is also swallowed
        so the pipeline degrades gracefully to vector-only retrieval.
        """
        if not settings.OPENAI_API_KEY:
            logger.warning(
                "OPENAI_API_KEY not configured; skipping graph extraction for document %s",
                document_id,
            )
            return

        chunks = await self.repo.get_chunks_by_document(document_id)
        if not chunks:
            return

        try:
            llm = get_llm_provider()
            store = get_graph_store()
        except Exception as e:
            logger.warning(
                "Graph store unavailable for document %s; skipping: %s", document_id, str(e)
            )
            return

        total_entities = 0
        total_relationships = 0

        for chunk in chunks:
            import asyncio

            try:
                extracted = await asyncio.wait_for(
                    llm.extract_entities(chunk.content),
                    timeout=10.0,
                )
            except asyncio.TimeoutError:
                logger.warning(
                    "extract_entities timed out for chunk %s (document %s); skipping",
                    chunk.id,
                    document_id,
                )
                continue
            except Exception as e:
                logger.warning(
                    "extract_entities failed for chunk %s: %s; skipping", chunk.id, str(e)
                )
                continue

            entities = extracted.get("entities", [])
            relationships = extracted.get("relationships", [])

            # Store entities
            entity_ids: dict[str, str] = {}  # entity text -> stable node id
            for entity in entities:
                try:
                    node_id = await store.add_entity(entity, document_id, chunk.id)
                    entity_ids[entity["text"]] = node_id
                    total_entities += 1
                except Exception as e:
                    logger.warning("Failed to store entity %s: %s", entity.get("text"), str(e))

            # Store relationships (both endpoints must have been stored)
            for rel in relationships:
                source = rel.get("source")
                target = rel.get("target")
                rel_type = rel.get("type", "RELATES_TO")
                if source in entity_ids and target in entity_ids:
                    try:
                        await store.add_relationship(
                            source_id=entity_ids[source],
                            target_id=entity_ids[target],
                            rel_type=rel_type,
                            metadata={"document_id": document_id, "chunk_id": chunk.id},
                        )
                        total_relationships += 1
                    except Exception as e:
                        logger.warning(
                            "Failed to store relationship %s->%s: %s", source, target, str(e)
                        )

        logger.info(
            "Graph extraction complete for document %s — %d entities, %d relationships",
            document_id,
            total_entities,
            total_relationships,
        )


async def run_processing_pipeline(document_id: str) -> None:
    """Background task entry point — creates its own DB session.

    Called via FastAPI BackgroundTasks after upload so the request session
    is not reused across async boundaries. Exceptions are caught here so
    a failing background task never crashes the server or leaks into tests.
    """
    from app.infrastructure.database import async_session_factory

    try:
        async with async_session_factory() as session:
            service = IndexingService(session)
            await service.process_document(document_id)
    except Exception as e:
        logger.error(
            "run_processing_pipeline failed for document %s: %s", document_id, str(e)
        )
