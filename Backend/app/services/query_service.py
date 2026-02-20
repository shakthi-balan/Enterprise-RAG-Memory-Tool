"""Query Processing Service — Milestone 7.

Orchestrates the full RAG pipeline:
  embed → vector search → graph traversal → merge → LLM → citations → confidence
"""

import uuid
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ValidationException
from app.core.logging import get_logger
from app.infrastructure.graph.base import get_graph_store
from app.infrastructure.llm.base import get_llm_provider
from app.infrastructure.vector_store.base import get_vector_store
from app.repositories.document_repository import DocumentRepository
from app.schemas.query import Citation, QueryResponse

logger = get_logger(__name__)

# RAG system prompt injected for every query
_SYSTEM_PROMPT = (
    "You are an enterprise knowledge assistant. "
    "Answer the user's question using ONLY the provided context. "
    "Be concise and precise (aim for under 200 words). "
    "When the context contains conflicting information, acknowledge the conflict. "
    "If the context does not contain enough information to answer, say clearly: "
    "'I could not find relevant information in the knowledge base.' "
    "Do not invent facts not present in the context."
)

# Number of vector results to retrieve
_TOP_K = 10

# Maximum context characters passed to the LLM (keeps within typical context windows)
_MAX_CONTEXT_CHARS = 8000


class QueryService:
    def __init__(self, session: AsyncSession):
        self.repo = DocumentRepository(session)
        self.session = session

    async def execute(
        self,
        question: str,
        user_id: str,
        conversation_id: str | None = None,
    ) -> QueryResponse:
        """Run the full RAG pipeline and return a structured answer.

        Steps:
          1. Embed query
          2. Vector similarity search (top _TOP_K)
          3. Graph traversal for related entity context (best-effort)
          4. Merge + deduplicate results
          5. Build LLM context string
          6. Generate answer via LLM
          7. Format citations
          8. Compute confidence score
        """
        if not settings.OPENAI_API_KEY:
            raise ValidationException(
                "Query engine is not available: OPENAI_API_KEY is not configured."
            )

        llm = get_llm_provider()
        store = get_vector_store()

        # ── 1. Embed query ──────────────────────────────────────────────────
        embeddings = await llm.embed([question])
        query_embedding = embeddings[0]

        # ── 2. Vector search ────────────────────────────────────────────────
        vector_results = await store.search(query_embedding, top_k=_TOP_K)
        logger.info("Vector search returned %d results for query", len(vector_results))

        # ── 3. Graph traversal (best-effort; degrades gracefully) ───────────
        graph_context_lines: list[str] = []
        try:
            graph_store = get_graph_store()
            # Collect unique document_ids from vector results
            doc_ids = list({r["metadata"].get("document_id", "") for r in vector_results if r.get("metadata")})
            for doc_id in doc_ids[:3]:  # limit graph queries to top-3 docs
                rels = await graph_store.get_document_relationships(doc_id)
                for rel in rels[:10]:  # cap per-document relationships
                    line = f"{rel.get('source')} --[{rel.get('relationship_type')}]--> {rel.get('target')}"
                    graph_context_lines.append(line)
        except Exception as e:
            logger.warning("Graph traversal skipped: %s", str(e))

        # ── 4. Merge & deduplicate ──────────────────────────────────────────
        # Vector results are already ranked by the store; deduplicate by chunk_id
        seen_chunk_ids: set[str] = set()
        merged: list[dict] = []
        for r in vector_results:
            chunk_id = r.get("id", "")
            if chunk_id not in seen_chunk_ids:
                seen_chunk_ids.add(chunk_id)
                merged.append(r)

        # ── 5. Build context string ─────────────────────────────────────────
        context_parts: list[str] = []
        total_chars = 0
        for r in merged:
            meta = r.get("metadata") or {}
            content = meta.get("content", "")
            doc_id = meta.get("document_id", "")
            page = meta.get("page_number") or meta.get("page")
            page_str = f" (page {page})" if page else ""
            excerpt = f"[Source: doc={doc_id}{page_str}]\n{content}"
            if total_chars + len(excerpt) > _MAX_CONTEXT_CHARS:
                break
            context_parts.append(excerpt)
            total_chars += len(excerpt)

        if graph_context_lines:
            graph_section = "Knowledge Graph relationships:\n" + "\n".join(graph_context_lines)
            context_parts.append(graph_section)

        context = "\n\n---\n\n".join(context_parts)

        # ── 6. Generate answer ──────────────────────────────────────────────
        if not context.strip():
            answer = "I could not find relevant information in the knowledge base."
        else:
            answer = await llm.complete(_SYSTEM_PROMPT, question, context)

        # ── 7. Format citations ─────────────────────────────────────────────
        citations = await self._build_citations(merged)

        # ── 8. Confidence scoring ───────────────────────────────────────────
        confidence = self._calculate_confidence(citations)

        return QueryResponse(
            answer=answer,
            citations=citations,
            confidence=confidence,
            conversation_id=conversation_id,
            message_id=str(uuid.uuid4()),
        )

    async def stream(
        self,
        question: str,
        user_id: str,
        conversation_id: str | None = None,
    ) -> AsyncIterator[str]:
        """Run RAG pipeline (retrieval only), then stream the LLM answer as SSE.

        Yields SSE-formatted strings:
          data: {"type": "token",    "data": "<token>"}
          data: {"type": "citation", "data": "<json>"}
          data: {"type": "done",     "data": ""}
        """
        if not settings.OPENAI_API_KEY:
            yield _sse("error", "Query engine is not available: OPENAI_API_KEY is not configured.")
            return

        llm = get_llm_provider()
        store = get_vector_store()

        # Embed + search (same as non-streaming)
        embeddings = await llm.embed([question])
        vector_results = await store.search(embeddings[0], top_k=_TOP_K)

        # Graph traversal
        graph_context_lines: list[str] = []
        try:
            graph_store = get_graph_store()
            doc_ids = list({r["metadata"].get("document_id", "") for r in vector_results if r.get("metadata")})
            for doc_id in doc_ids[:3]:
                rels = await graph_store.get_document_relationships(doc_id)
                for rel in rels[:10]:
                    line = f"{rel.get('source')} --[{rel.get('relationship_type')}]--> {rel.get('target')}"
                    graph_context_lines.append(line)
        except Exception as e:
            logger.warning("Graph traversal skipped in stream: %s", str(e))

        # Build context
        seen: set[str] = set()
        merged: list[dict] = []
        for r in vector_results:
            cid = r.get("id", "")
            if cid not in seen:
                seen.add(cid)
                merged.append(r)

        context_parts: list[str] = []
        total_chars = 0
        for r in merged:
            meta = r.get("metadata") or {}
            content = meta.get("content", "")
            doc_id = meta.get("document_id", "")
            page = meta.get("page_number") or meta.get("page")
            page_str = f" (page {page})" if page else ""
            excerpt = f"[Source: doc={doc_id}{page_str}]\n{content}"
            if total_chars + len(excerpt) > _MAX_CONTEXT_CHARS:
                break
            context_parts.append(excerpt)
            total_chars += len(excerpt)

        if graph_context_lines:
            context_parts.append("Knowledge Graph relationships:\n" + "\n".join(graph_context_lines))

        context = "\n\n---\n\n".join(context_parts)

        # Stream tokens
        if not context.strip():
            yield _sse("token", "I could not find relevant information in the knowledge base.")
        else:
            async for token in llm.complete_stream(_SYSTEM_PROMPT, question, context):
                yield _sse("token", token)

        # Send citations after streaming completes
        citations = await self._build_citations(merged)
        for citation in citations:
            yield _sse("citation", citation.model_dump_json())

        yield _sse("done", "")

    # ── Helpers ──────────────────────────────────────────────────────────────

    async def _build_citations(self, results: list[dict]) -> list[Citation]:
        """Map vector search results to Citation objects.

        Looks up original_filename from the DB for each unique document_id.
        """
        # Collect unique document_ids for batch DB lookup
        doc_id_to_name: dict[str, str] = {}
        for r in results:
            doc_id = (r.get("metadata") or {}).get("document_id", "")
            if doc_id and doc_id not in doc_id_to_name:
                doc = await self.repo.get_by_id(doc_id)
                doc_id_to_name[doc_id] = doc.original_filename if doc else doc_id

        citations: list[Citation] = []
        for r in results:
            meta = r.get("metadata") or {}
            doc_id = meta.get("document_id", "")
            if not doc_id:
                continue
            raw_score = r.get("score")
            # Chroma returns cosine distance (0 = identical); normalise to similarity.
            # Pinecone returns cosine similarity (1 = identical). We detect by range.
            score = _normalise_score(raw_score)

            content = meta.get("content", "")
            page_val = meta.get("page_number") or meta.get("page")
            page = int(page_val) if page_val is not None else None

            citations.append(
                Citation(
                    document_id=doc_id,
                    document_name=doc_id_to_name.get(doc_id, doc_id),
                    page=page,
                    excerpt=content[:300],
                    relevance_score=round(score, 4),
                    chunk_id=r.get("id", ""),
                )
            )
        return citations

    @staticmethod
    def _calculate_confidence(citations: list[Citation]) -> str:
        """High / Medium / Low based on unique source count and avg relevance.

        High   : 3+ unique source documents
        Medium : 2 unique source documents
        Low    : 0-1 unique source documents
        """
        unique_docs = {c.document_id for c in citations}
        n = len(unique_docs)
        if n >= 3:
            return "high"
        if n == 2:
            return "medium"
        return "low"


# ── Module-level helpers ──────────────────────────────────────────────────────

def _sse(event_type: str, data: str) -> str:
    """Format a single Server-Sent Event line."""
    import json

    payload = json.dumps({"type": event_type, "data": data})
    return f"data: {payload}\n\n"


def _normalise_score(raw: float | None) -> float:
    """Clamp a store similarity score to [0, 1].

    All vector stores are expected to return higher-is-better similarity scores
    (ChromaStore converts its cosine distance to similarity before returning).
    Clamp to [0, 1] to guard against numerical edge cases.
    """
    if raw is None:
        return 0.5  # unknown → neutral
    return max(0.0, min(1.0, float(raw)))
