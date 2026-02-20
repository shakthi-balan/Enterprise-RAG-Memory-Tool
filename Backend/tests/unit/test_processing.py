"""Tests for Milestone 4 — parsers, chunking, and the indexing pipeline."""

import uuid

import pytest

from app.infrastructure.document_parsers.base import chunk_text, get_parser


# ── chunk_text utility ──────────────────────────────────────────────────────


def test_chunk_text_basic():
    """Long content is split into multiple chunks with sequential indexes."""
    pages = [{"content": "word " * 2000, "page_number": 1, "metadata": {}}]
    chunks = chunk_text(pages, chunk_size=100, chunk_overlap=20)
    assert len(chunks) > 1
    for i, c in enumerate(chunks):
        assert c["chunk_index"] == i
        assert c["token_count"] > 0


def test_chunk_text_skips_empty_pages():
    """Pages with blank content are silently skipped."""
    pages = [
        {"content": "", "page_number": 1, "metadata": {}},
        {"content": "   ", "page_number": 2, "metadata": {}},
        {"content": "Hello world", "page_number": 3, "metadata": {}},
    ]
    chunks = chunk_text(pages)
    assert len(chunks) == 1
    assert chunks[0]["content"] == "Hello world"
    assert chunks[0]["page_number"] == 3


def test_chunk_text_preserves_metadata():
    """Page metadata and page_number are passed through to each chunk."""
    pages = [{"content": "Short text", "page_number": 7, "metadata": {"source": "/a.txt"}}]
    chunks = chunk_text(pages)
    assert chunks[0]["page_number"] == 7
    assert chunks[0]["metadata"]["source"] == "/a.txt"


def test_chunk_text_empty_input():
    assert chunk_text([]) == []


# ── parser factory ──────────────────────────────────────────────────────────


def test_get_parser_all_supported_types():
    for ext in (".pdf", ".docx", ".txt", ".xlsx", ".xls", ".pptx"):
        parser = get_parser(ext)
        assert parser.supports(ext)


def test_get_parser_unsupported_raises():
    with pytest.raises(ValueError, match="No parser available"):
        get_parser(".csv")


# ── TXT parser ──────────────────────────────────────────────────────────────


def test_txt_parser_basic(tmp_path):
    from app.infrastructure.document_parsers.txt_parser import TXTParser

    f = tmp_path / "sample.txt"
    f.write_text("First paragraph.\n\nSecond paragraph.\n\nThird paragraph.")
    pages = TXTParser().parse(str(f))
    full_text = " ".join(p["content"] for p in pages)
    assert "First paragraph" in full_text
    assert "Third paragraph" in full_text


def test_txt_parser_missing_file():
    from app.infrastructure.document_parsers.txt_parser import TXTParser

    with pytest.raises(Exception):
        TXTParser().parse("/nonexistent/path/missing.txt")


def test_txt_parser_supports_only_txt():
    from app.infrastructure.document_parsers.txt_parser import TXTParser

    parser = TXTParser()
    assert parser.supports(".txt")
    assert not parser.supports(".pdf")
    assert not parser.supports(".docx")


# ── IndexingService pipeline ────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_process_document_success(tmp_path):
    """Full pipeline: txt file → parse → chunk → stored → status = processed."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.repositories.document_repository import DocumentRepository
    from app.services.indexing_service import IndexingService

    content = "Enterprise knowledge base entry.\n\n" * 100
    f = tmp_path / "knowledge.txt"
    f.write_text(content)

    async with TestSessionFactory() as session:
        doc = Document(
            id=str(uuid.uuid4()),
            filename="knowledge.txt",
            original_filename="knowledge.txt",
            file_type=".txt",
            file_size=len(content),
            file_path=str(f),
            uploaded_by="00000000-0000-0000-0000-000000000000",
        )
        session.add(doc)
        await session.flush()
        doc_id = doc.id

        service = IndexingService(session)
        await service.process_document(doc_id)

        repo = DocumentRepository(session)
        updated = await repo.get_by_id(doc_id)
        chunks = await repo.get_chunks_by_document(doc_id)

    assert updated.status == "processed"
    assert len(chunks) > 0
    assert chunks[0].chunk_index == 0
    assert all(c.document_id == doc_id for c in chunks)


@pytest.mark.asyncio
async def test_process_document_sets_processing_then_processed(tmp_path):
    """Status transitions: uploaded → processing (implicit) → processed."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.repositories.document_repository import DocumentRepository
    from app.services.indexing_service import IndexingService

    content = "Short content."
    f = tmp_path / "short.txt"
    f.write_text(content)

    async with TestSessionFactory() as session:
        doc = Document(
            id=str(uuid.uuid4()),
            filename="short.txt",
            original_filename="short.txt",
            file_type=".txt",
            file_size=len(content),
            file_path=str(f),
            uploaded_by="00000000-0000-0000-0000-000000000000",
        )
        session.add(doc)
        await session.flush()
        doc_id = doc.id

        service = IndexingService(session)
        await service.process_document(doc_id)

        repo = DocumentRepository(session)
        updated = await repo.get_by_id(doc_id)

    assert updated.status == "processed"
    assert updated.error_message is None


@pytest.mark.asyncio
async def test_process_document_failed_on_missing_file():
    """Processing a non-existent file sets status to failed with an error message."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.repositories.document_repository import DocumentRepository
    from app.services.indexing_service import IndexingService

    async with TestSessionFactory() as session:
        doc = Document(
            id=str(uuid.uuid4()),
            filename="gone.txt",
            original_filename="gone.txt",
            file_type=".txt",
            file_size=0,
            file_path="/nonexistent/path/gone.txt",
            uploaded_by="00000000-0000-0000-0000-000000000000",
        )
        session.add(doc)
        await session.flush()
        doc_id = doc.id

        service = IndexingService(session)
        await service.process_document(doc_id)

        repo = DocumentRepository(session)
        updated = await repo.get_by_id(doc_id)

    assert updated.status == "failed"
    assert updated.error_message is not None


@pytest.mark.asyncio
async def test_process_document_not_found_is_noop():
    """process_document with an unknown ID completes without raising."""
    from tests.conftest import TestSessionFactory

    from app.services.indexing_service import IndexingService

    async with TestSessionFactory() as session:
        service = IndexingService(session)
        await service.process_document("nonexistent-id")  # should not raise


# ── DocumentService integration after processing ────────────────────────────


@pytest.mark.asyncio
async def test_get_document_status_after_processing(tmp_path):
    """get_document_status returns real chunk counts after processing."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.services.document_service import DocumentService
    from app.services.indexing_service import IndexingService

    content = "Status check content.\n\n" * 80
    f = tmp_path / "status_doc.txt"
    f.write_text(content)

    async with TestSessionFactory() as session:
        doc = Document(
            id=str(uuid.uuid4()),
            filename="status_doc.txt",
            original_filename="status_doc.txt",
            file_type=".txt",
            file_size=len(content),
            file_path=str(f),
            uploaded_by="00000000-0000-0000-0000-000000000000",
        )
        session.add(doc)
        await session.flush()
        doc_id = doc.id

        # Process
        indexing_svc = IndexingService(session)
        await indexing_svc.process_document(doc_id)

        # Query status via DocumentService
        doc_svc = DocumentService(session)
        status = await doc_svc.get_document_status(doc_id)
        detail = await doc_svc.get_document(doc_id)

    assert status.status == "processed"
    assert status.chunks_total > 0
    assert status.chunks_processed == status.chunks_total
    assert detail.chunk_count > 0
