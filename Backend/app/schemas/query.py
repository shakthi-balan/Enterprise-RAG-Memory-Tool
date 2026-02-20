"""Query Pydantic schemas — Milestone 7."""

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    conversation_id: str | None = None  # TODO (Milestone 8): used for conversational context


class Citation(BaseModel):
    document_id: str
    document_name: str       # original_filename from DB
    page: int | None = None  # page_number from chunk metadata (None for flat docs)
    excerpt: str             # first 300 chars of the chunk content
    relevance_score: float   # normalised 0.0–1.0 (higher = more relevant)
    chunk_id: str


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    confidence: str          # "high" | "medium" | "low"
    conversation_id: str | None = None  # TODO (Milestone 8)
    message_id: str


class QueryStreamEvent(BaseModel):
    """SSE payload for streaming responses."""

    type: str   # "token" | "citation" | "done" | "error"
    data: str   # token text, JSON-serialised Citation, or empty string
