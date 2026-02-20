"""Document Pydantic schemas."""

from datetime import datetime

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    uploaded_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentDetailResponse(DocumentResponse):
    chunk_count: int = 0
    embedding_status: str = "pending"
    graph_status: str = "pending"


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    per_page: int


class DocumentStatusResponse(BaseModel):
    status: str
    chunks_processed: int = 0
    chunks_total: int = 0
    embeddings_done: bool = False
    graph_done: bool = False


class EmbeddingStatusResponse(BaseModel):
    document_id: str
    total_chunks: int
    embedded_chunks: int
    failed_chunks: int
    pending_chunks: int
    status: str  # "pending" | "in_progress" | "completed" | "failed"


# TODO (Milestone 4 - chunk schemas):
# class ChunkResponse(BaseModel):
#     id: str
#     document_id: str
#     content_preview: str  # first 200 chars
#     chunk_index: int
#     page_number: int | None
#     token_count: int


# ── Milestone 6 — Graph schemas ──────────────────────────────────────────────

class EntityResponse(BaseModel):
    text: str
    type: str
    chunk_id: str | None = None
    document_ids: list[str] = []


class RelationshipResponse(BaseModel):
    source: str
    relationship_type: str
    target: str


class DocumentEntitiesResponse(BaseModel):
    document_id: str
    total: int
    entities: list[EntityResponse]


class DocumentRelationshipsResponse(BaseModel):
    document_id: str
    total: int
    relationships: list[RelationshipResponse]
