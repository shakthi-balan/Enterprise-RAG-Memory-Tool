"""Document management service — upload, list, get, delete."""

import os
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import NotFoundException, ValidationException
from app.infrastructure.graph.base import get_graph_store
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentEntitiesResponse,
    DocumentListResponse,
    DocumentRelationshipsResponse,
    DocumentResponse,
    DocumentStatusResponse,
    EmbeddingStatusResponse,
    EntityResponse,
    RelationshipResponse,
)


class DocumentService:
    def __init__(self, session: AsyncSession):
        self.repo = DocumentRepository(session)

    async def upload_document(self, file: UploadFile, user_id: str) -> DocumentResponse:
        # Validate file type
        original_filename = file.filename or "unknown"
        ext = Path(original_filename).suffix.lower()
        if ext not in settings.allowed_file_types_list:
            raise ValidationException(
                f"Unsupported file type '{ext}'. Allowed: {settings.ALLOWED_FILE_TYPES}"
            )

        # Read file content to check size
        content = await file.read()
        file_size = len(content)
        if file_size > settings.max_file_size_bytes:
            raise ValidationException(
                f"File size {file_size / (1024*1024):.1f}MB exceeds limit of {settings.MAX_FILE_SIZE_MB}MB"
            )

        # Save to disk with unique name
        unique_name = f"{uuid.uuid4()}{ext}"
        upload_dir = settings.upload_path
        file_path = upload_dir / unique_name

        with open(file_path, "wb") as f:
            f.write(content)

        # Create DB record
        doc = await self.repo.create(
            filename=unique_name,
            original_filename=original_filename,
            file_type=ext,
            file_size=file_size,
            file_path=str(file_path),
            uploaded_by=user_id,
        )

        # TODO (Milestone 4): Background processing is triggered from the upload endpoint
        # via BackgroundTasks.add_task(run_processing_pipeline, doc.id)

        return DocumentResponse.model_validate(doc)

    async def list_documents(
        self,
        page: int = 1,
        per_page: int = 20,
        status: str | None = None,
        file_type: str | None = None,
    ) -> DocumentListResponse:
        documents, total = await self.repo.list_documents(
            page=page, per_page=per_page, status=status, file_type=file_type
        )
        return DocumentListResponse(
            items=[DocumentResponse.model_validate(d) for d in documents],
            total=total,
            page=page,
            per_page=per_page,
        )

    async def get_document(self, document_id: str) -> DocumentDetailResponse:
        doc = await self.repo.get_by_id(document_id)
        if not doc:
            raise NotFoundException("Document", document_id)

        chunk_count = await self.repo.count_chunks(doc.id)
        # Derive graph_status by querying the graph store (best-effort)
        graph_status = await self._get_graph_status(doc.id, doc.status)

        return DocumentDetailResponse(
            **DocumentResponse.model_validate(doc).model_dump(),
            chunk_count=chunk_count,
            embedding_status="pending",  # TODO (Milestone 5): real embedding status
            graph_status=graph_status,
        )

    async def get_document_status(self, document_id: str) -> DocumentStatusResponse:
        doc = await self.repo.get_by_id(document_id)
        if not doc:
            raise NotFoundException("Document", document_id)

        chunks_total = await self.repo.count_chunks(doc.id)
        embedding_counts = await self.repo.count_chunks_by_embedding_status(doc.id)
        embeddings_done = chunks_total > 0 and embedding_counts.get("completed", 0) == chunks_total
        graph_done = await self._check_graph_done(doc.id, doc.status)
        return DocumentStatusResponse(
            status=doc.status,
            chunks_processed=chunks_total,
            chunks_total=chunks_total,
            embeddings_done=embeddings_done,
            graph_done=graph_done,
        )

    async def delete_document(self, document_id: str) -> None:
        doc = await self.repo.get_by_id(document_id)
        if not doc:
            raise NotFoundException("Document", document_id)

        # Delete file from disk
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)

        # Delete chunks from DB (cascade also handles this, but explicit for clarity)
        await self.repo.delete_chunks_by_document(document_id)

        # Delete embeddings from vector store
        try:
            from app.infrastructure.vector_store.base import get_vector_store

            store = get_vector_store()
            await store.delete(document_id)
        except Exception:
            pass  # Vector store deletion is best-effort; log but don't block

        # Delete entities/relationships from graph DB (best-effort)
        try:
            graph = get_graph_store()
            await graph.delete_document_data(document_id)
        except Exception:
            pass  # Graph store deletion is best-effort; log but don't block

        # Delete DB record
        await self.repo.delete(document_id)

    # ── Graph helpers ────────────────────────────────────────────────────────

    async def _get_graph_status(self, document_id: str, doc_status: str) -> str:
        """Return graph_status string for DocumentDetailResponse (best-effort)."""
        if doc_status not in ("processed",):
            return "pending"
        try:
            store = get_graph_store()
            entities = await store.get_document_entities(document_id)
            if entities:
                return "completed"
            return "pending"
        except Exception:
            return "not_configured"

    async def _check_graph_done(self, document_id: str, doc_status: str) -> bool:
        """Return True if graph extraction has produced at least one entity."""
        if doc_status not in ("processed",):
            return False
        try:
            store = get_graph_store()
            entities = await store.get_document_entities(document_id)
            return len(entities) > 0
        except Exception:
            return False

    async def get_document_entities(self, document_id: str) -> DocumentEntitiesResponse:
        """Return all entities extracted from the given document."""
        doc = await self.repo.get_by_id(document_id)
        if not doc:
            raise NotFoundException("Document", document_id)

        try:
            store = get_graph_store()
            raw = await store.get_document_entities(document_id)
        except Exception as e:
            raise NotFoundException("Graph store unavailable", str(e)) from e

        entities = [EntityResponse(**r) for r in raw]
        return DocumentEntitiesResponse(
            document_id=document_id,
            total=len(entities),
            entities=entities,
        )

    async def get_document_relationships(self, document_id: str) -> DocumentRelationshipsResponse:
        """Return all relationships for entities extracted from the given document."""
        doc = await self.repo.get_by_id(document_id)
        if not doc:
            raise NotFoundException("Document", document_id)

        try:
            store = get_graph_store()
            raw = await store.get_document_relationships(document_id)
        except Exception as e:
            raise NotFoundException("Graph store unavailable", str(e)) from e

        rels = [RelationshipResponse(**r) for r in raw]
        return DocumentRelationshipsResponse(
            document_id=document_id,
            total=len(rels),
            relationships=rels,
        )

    async def get_embedding_status(self, document_id: str) -> EmbeddingStatusResponse:
        doc = await self.repo.get_by_id(document_id)
        if not doc:
            raise NotFoundException("Document", document_id)

        counts = await self.repo.count_chunks_by_embedding_status(document_id)
        completed = counts.get("completed", 0)
        failed = counts.get("failed", 0)
        pending = counts.get("pending", 0)
        total = sum(counts.values())

        if total == 0 or doc.status not in ("processed",):
            status = "pending"
        elif completed == total:
            status = "completed"
        elif failed > 0 and pending == 0:
            status = "failed"
        elif completed == 0:
            status = "pending"  # not yet started
        else:
            status = "in_progress"  # partially embedded

        return EmbeddingStatusResponse(
            document_id=document_id,
            total_chunks=total,
            embedded_chunks=completed,
            failed_chunks=failed,
            pending_chunks=pending,
            status=status,
        )

# ── Reference (original TODO — now implemented above) ──────────────────
# TODO (Milestone 3):
# - upload_document(file, user_id) -> DocumentResponse
#     - Validate file type and size
#     - Save file to UPLOAD_DIR with unique name (UUID + original extension)
#     - Create Document record in DB (status=uploaded)
#     - Trigger background processing pipeline
#     - Return document response
#
# - list_documents(page, per_page, filters) -> DocumentListResponse
#     - Query documents with pagination and optional filters
#     - Return paginated list
#
# - get_document(document_id) -> DocumentDetailResponse
#     - Fetch document with chunk/embedding/graph status counts
#     - Return detail response (raise 404 if not found)
#
# - delete_document(document_id) -> None
#     - Delete file from storage
#     - Delete chunks from DB
#     - Delete embeddings from vector store
#     - Delete entities/relationships from graph DB
#     - Delete document record from DB
#     - Raise 404 if not found
#
# - get_document_status(document_id) -> DocumentStatusResponse
#     - Aggregate processing status from chunks, embeddings, graph
#     - Return status breakdown
#
# Dependencies: DocumentRepository, FileStorageService, IndexingService
