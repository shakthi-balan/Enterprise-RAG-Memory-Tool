"""Tests for Milestone 5 — embedding pipeline and embeddings/status endpoint."""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ── Helpers ─────────────────────────────────────────────────────────────────


def _fake_embeddings(n: int, dim: int = 10) -> list[list[float]]:
    """Return n fake embedding vectors of dimension dim."""
    return [[float(i) / dim] * dim for i in range(n)]


async def _make_processed_doc(session, tmp_path, content="Enterprise text.\n\n" * 50):
    """Create a Document + process it (creates chunks). Returns doc_id."""
    from app.models.document import Document
    from app.services.indexing_service import IndexingService

    f = tmp_path / f"{uuid.uuid4()}.txt"
    f.write_text(content)

    doc = Document(
        id=str(uuid.uuid4()),
        filename=f.name,
        original_filename=f.name,
        file_type=".txt",
        file_size=len(content),
        file_path=str(f),
        uploaded_by="00000000-0000-0000-0000-000000000000",
    )
    session.add(doc)
    await session.flush()
    doc_id = doc.id

    # Run text extraction only (OPENAI_API_KEY is empty → embedding skipped automatically)
    svc = IndexingService(session)
    await svc.process_document(doc_id)
    return doc_id


# ── EmbeddingStatusResponse schema ──────────────────────────────────────────


def test_embedding_status_response_fields():
    from app.schemas.document import EmbeddingStatusResponse

    r = EmbeddingStatusResponse(
        document_id="x",
        total_chunks=5,
        embedded_chunks=3,
        failed_chunks=1,
        pending_chunks=1,
        status="in_progress",
    )
    assert r.total_chunks == 5
    assert r.status == "in_progress"


# ── DocumentService.get_embedding_status ────────────────────────────────────


@pytest.mark.asyncio
async def test_get_embedding_status_no_chunks(tmp_path):
    """A document with no chunks reports status = pending."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.services.document_service import DocumentService

    async with TestSessionFactory() as session:
        doc = Document(
            id=str(uuid.uuid4()),
            filename="empty.txt",
            original_filename="empty.txt",
            file_type=".txt",
            file_size=0,
            file_path="/tmp/empty.txt",
            uploaded_by="00000000-0000-0000-0000-000000000000",
        )
        session.add(doc)
        await session.flush()

        svc = DocumentService(session)
        status = await svc.get_embedding_status(doc.id)

    assert status.status == "pending"
    assert status.total_chunks == 0
    assert status.embedded_chunks == 0


@pytest.mark.asyncio
async def test_get_embedding_status_after_processing_all_pending(tmp_path):
    """After text extraction but before embedding, all chunks are pending."""
    from tests.conftest import TestSessionFactory

    from app.services.document_service import DocumentService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)
        svc = DocumentService(session)
        status = await svc.get_embedding_status(doc_id)

    assert status.total_chunks > 0
    assert status.pending_chunks == status.total_chunks
    assert status.embedded_chunks == 0
    assert status.status == "pending"


@pytest.mark.asyncio
async def test_get_embedding_status_completed(tmp_path):
    """When all chunks are embedded, status = completed."""
    from tests.conftest import TestSessionFactory

    from app.repositories.document_repository import DocumentRepository
    from app.services.document_service import DocumentService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        repo = DocumentRepository(session)
        chunks = await repo.get_chunks_by_document(doc_id)
        chunk_ids = [c.id for c in chunks]
        await repo.update_chunks_embedding_status(chunk_ids, "completed")
        await session.commit()

        svc = DocumentService(session)
        status = await svc.get_embedding_status(doc_id)

    assert status.status == "completed"
    assert status.embedded_chunks == status.total_chunks
    assert status.pending_chunks == 0


@pytest.mark.asyncio
async def test_get_embedding_status_not_found():
    from tests.conftest import TestSessionFactory

    from app.core.exceptions import NotFoundException
    from app.services.document_service import DocumentService

    async with TestSessionFactory() as session:
        svc = DocumentService(session)
        with pytest.raises(NotFoundException):
            await svc.get_embedding_status("nonexistent-id")


# ── embed_document_chunks ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_embed_document_chunks_skipped_when_no_api_key(tmp_path):
    """embed_document_chunks is a no-op when OPENAI_API_KEY is empty."""
    from tests.conftest import TestSessionFactory

    from app.repositories.document_repository import DocumentRepository
    from app.services.indexing_service import IndexingService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        # OPENAI_API_KEY defaults to "" in test env — embedding should be skipped
        svc = IndexingService(session)
        await svc.embed_document_chunks(doc_id)

        repo = DocumentRepository(session)
        chunks = await repo.get_chunks_by_document(doc_id)

    # All chunks should still be "pending" since embedding was skipped
    assert all(c.embedding_status == "pending" for c in chunks)


@pytest.mark.asyncio
async def test_embed_document_chunks_success(tmp_path):
    """Mocked LLM + vector store: chunks get embedding_status = completed."""
    from tests.conftest import TestSessionFactory

    from app.repositories.document_repository import DocumentRepository
    from app.services.indexing_service import IndexingService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        repo = DocumentRepository(session)
        chunks = await repo.get_chunks_by_document(doc_id)
        n_chunks = len(chunks)
        assert n_chunks > 0

        mock_llm = AsyncMock()
        mock_llm.embed.side_effect = lambda texts: _fake_embeddings(len(texts))

        mock_store = AsyncMock()

        with (
            patch("app.services.indexing_service.settings") as mock_settings,
            patch("app.services.indexing_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.indexing_service.get_vector_store", return_value=mock_store),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"
            mock_settings.EMBEDDING_BATCH_SIZE = 100

            svc = IndexingService(session)
            await svc.embed_document_chunks(doc_id)

        updated_chunks = await repo.get_chunks_by_document(doc_id)

    assert all(c.embedding_status == "completed" for c in updated_chunks)
    mock_store.index.assert_called()


@pytest.mark.asyncio
async def test_embed_document_chunks_partial_failure(tmp_path):
    """If one batch fails, those chunks are marked failed; others succeed."""
    from tests.conftest import TestSessionFactory

    from app.repositories.document_repository import DocumentRepository
    from app.services.indexing_service import IndexingService

    # Use long content to guarantee multiple chunks (default chunk_size=1024 tokens ≈ 4096 chars)
    long_content = "Enterprise AI knowledge processing content. " * 300  # ~13200 chars → 3+ chunks
    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path, content=long_content)

        repo = DocumentRepository(session)
        chunks = await repo.get_chunks_by_document(doc_id)
        assert len(chunks) > 0

        call_count = {"n": 0}

        async def flaky_embed(texts):
            call_count["n"] += 1
            if call_count["n"] == 1:
                raise RuntimeError("API rate limit")
            return _fake_embeddings(len(texts))

        mock_llm = AsyncMock()
        mock_llm.embed.side_effect = flaky_embed
        mock_store = AsyncMock()

        with (
            patch("app.services.indexing_service.settings") as mock_settings,
            patch("app.services.indexing_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.indexing_service.get_vector_store", return_value=mock_store),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"
            mock_settings.EMBEDDING_BATCH_SIZE = 1  # 1 chunk per batch to force multiple calls

            svc = IndexingService(session)
            await svc.embed_document_chunks(doc_id)

        updated_chunks = await repo.get_chunks_by_document(doc_id)

    statuses = {c.embedding_status for c in updated_chunks}
    # First batch failed, rest succeeded (with batch_size=1)
    assert "failed" in statuses
    assert "completed" in statuses


@pytest.mark.asyncio
async def test_embed_document_chunks_no_pending(tmp_path):
    """If all chunks already have a non-pending status, embed call is skipped."""
    from tests.conftest import TestSessionFactory

    from app.repositories.document_repository import DocumentRepository
    from app.services.indexing_service import IndexingService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        repo = DocumentRepository(session)
        chunks = await repo.get_chunks_by_document(doc_id)
        await repo.update_chunks_embedding_status([c.id for c in chunks], "completed")
        await session.commit()

        mock_llm = AsyncMock()
        mock_store = AsyncMock()

        with (
            patch("app.services.indexing_service.settings") as mock_settings,
            patch("app.services.indexing_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.indexing_service.get_vector_store", return_value=mock_store),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"
            mock_settings.EMBEDDING_BATCH_SIZE = 100

            svc = IndexingService(session)
            await svc.embed_document_chunks(doc_id)

    mock_llm.embed.assert_not_called()


# ── GET /documents/{id}/embeddings/status endpoint ──────────────────────────


@pytest.mark.asyncio
async def test_embeddings_status_endpoint(client):
    """Endpoint returns 200 with correct schema after upload."""
    import io

    await client.post(
        "/api/v1/auth/register",
        json={"email": "admin5@test.com", "password": "securepass123", "role": "admin"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin5@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    upload = await client.post(
        "/api/v1/documents/upload",
        files=[("files", ("note.txt", io.BytesIO(b"Hello world"), "text/plain"))],
        headers=headers,
    )
    doc_id = upload.json()[0]["id"]

    status_resp = await client.get(
        f"/api/v1/documents/{doc_id}/embeddings/status",
        headers=headers,
    )
    assert status_resp.status_code == 200
    data = status_resp.json()
    assert data["document_id"] == doc_id
    assert "total_chunks" in data
    assert "embedded_chunks" in data
    assert "status" in data


@pytest.mark.asyncio
async def test_embeddings_status_endpoint_404(client):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "admin6@test.com", "password": "securepass123", "role": "admin"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin6@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    r = await client.get(
        "/api/v1/documents/nonexistent-id/embeddings/status",
        headers=headers,
    )
    assert r.status_code == 404
