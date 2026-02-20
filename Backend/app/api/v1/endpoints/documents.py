"""Document management endpoints — upload, list, get, delete."""

from fastapi import APIRouter, BackgroundTasks, Depends, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_admin
from app.models.user import User
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentEntitiesResponse,
    DocumentListResponse,
    DocumentRelationshipsResponse,
    DocumentResponse,
    DocumentStatusResponse,
    EmbeddingStatusResponse,
)
from app.services.document_service import DocumentService
from app.services.indexing_service import run_processing_pipeline

router = APIRouter()


@router.post("/upload", response_model=list[DocumentResponse], status_code=201)
async def upload_documents(
    files: list[UploadFile],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Upload one or more documents. Admin only. Triggers background processing per file."""
    service = DocumentService(db)
    results = []
    for file in files:
        doc = await service.upload_document(file=file, user_id=admin.id)
        results.append(doc)
        background_tasks.add_task(run_processing_pipeline, doc.id)
    return results


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status: str | None = Query(None),
    file_type: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """List all documents with pagination and optional filters."""
    service = DocumentService(db)
    return await service.list_documents(
        page=page, per_page=per_page, status=status, file_type=file_type
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get document detail with processing status."""
    service = DocumentService(db)
    return await service.get_document(document_id)


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get document processing status breakdown."""
    service = DocumentService(db)
    return await service.get_document_status(document_id)


@router.get("/{document_id}/embeddings/status", response_model=EmbeddingStatusResponse)
async def get_embedding_status(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get per-chunk embedding progress for a document."""
    service = DocumentService(db)
    return await service.get_embedding_status(document_id)


@router.get("/{document_id}/entities", response_model=DocumentEntitiesResponse)
async def get_document_entities(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get all entities extracted from a document (requires graph DB)."""
    service = DocumentService(db)
    return await service.get_document_entities(document_id)


@router.get("/{document_id}/relationships", response_model=DocumentRelationshipsResponse)
async def get_document_relationships(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get all relationships involving entities from a document (requires graph DB)."""
    service = DocumentService(db)
    return await service.get_document_relationships(document_id)


@router.delete("/{document_id}", status_code=200)
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Delete a document and all associated data. Admin only."""
    service = DocumentService(db)
    await service.delete_document(document_id)
    return {"message": "Document deleted successfully"}

# ── Reference (original TODO) ─────────────────────────────────────────
# TODO (Milestone 3):
# - POST /upload — Protected route (admin only), accept multipart file upload
# - GET / — Protected route, list all documents with pagination
# - GET /{document_id} — Protected route, document detail with processing status
# - DELETE /{document_id} — Protected route (admin only), delete document + associated data
# - GET /{document_id}/status — Protected route, processing status breakdown
