"""Tests for Milestone 6 — graph extraction pipeline and entity/relationship endpoints."""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ── Helpers ─────────────────────────────────────────────────────────────────


def _fake_extraction(entities=None, relationships=None) -> dict:
    """Return a fake LLM extraction result."""
    return {
        "entities": entities or [
            {"text": "Acme Corp", "type": "organization"},
            {"text": "Alice", "type": "person"},
        ],
        "relationships": relationships or [
            {"source": "Alice", "target": "Acme Corp", "type": "AUTHORED_BY"}
        ],
    }


async def _make_processed_doc(session, tmp_path, content="Enterprise text.\n\n" * 50):
    """Create a Document + run text extraction (no embedding, no API keys)."""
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

    svc = IndexingService(session)
    await svc.process_document(doc_id)
    return doc_id


# ── Schema tests ─────────────────────────────────────────────────────────────


def test_entity_response_fields():
    from app.schemas.document import EntityResponse

    e = EntityResponse(
        text="Acme Corp",
        type="organization",
        chunk_id="chunk-1",
        document_ids=["doc-1"],
    )
    assert e.text == "Acme Corp"
    assert e.type == "organization"


def test_relationship_response_fields():
    from app.schemas.document import RelationshipResponse

    r = RelationshipResponse(
        source="Alice",
        relationship_type="AUTHORED_BY",
        target="Acme Corp",
    )
    assert r.source == "Alice"
    assert r.relationship_type == "AUTHORED_BY"


def test_document_entities_response_fields():
    from app.schemas.document import DocumentEntitiesResponse, EntityResponse

    resp = DocumentEntitiesResponse(
        document_id="doc-1",
        total=1,
        entities=[EntityResponse(text="Alice", type="person")],
    )
    assert resp.total == 1
    assert resp.entities[0].text == "Alice"


def test_document_relationships_response_fields():
    from app.schemas.document import DocumentRelationshipsResponse, RelationshipResponse

    resp = DocumentRelationshipsResponse(
        document_id="doc-1",
        total=1,
        relationships=[
            RelationshipResponse(source="Alice", relationship_type="AUTHORED_BY", target="Acme")
        ],
    )
    assert resp.total == 1
    assert resp.relationships[0].target == "Acme"


# ── extract_graph_data (IndexingService) ─────────────────────────────────────


@pytest.mark.asyncio
async def test_extract_graph_data_skipped_when_no_api_key(tmp_path):
    """extract_graph_data is a no-op when OPENAI_API_KEY is empty."""
    from tests.conftest import TestSessionFactory

    from app.services.indexing_service import IndexingService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        mock_llm = AsyncMock()
        mock_store = AsyncMock()

        with (
            patch("app.services.indexing_service.settings") as mock_settings,
            patch("app.services.indexing_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.indexing_service.get_graph_store", return_value=mock_store),
        ):
            mock_settings.OPENAI_API_KEY = ""  # no key → skip

            svc = IndexingService(session)
            await svc.extract_graph_data(doc_id)

    mock_llm.extract_entities.assert_not_called()
    mock_store.add_entity.assert_not_called()


@pytest.mark.asyncio
async def test_extract_graph_data_success(tmp_path):
    """With mocked LLM + graph store, entities and relationships are stored."""
    from tests.conftest import TestSessionFactory

    from app.services.indexing_service import IndexingService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        mock_llm = AsyncMock()
        mock_llm.extract_entities.return_value = _fake_extraction()

        mock_store = AsyncMock()
        mock_store.add_entity.side_effect = lambda entity, doc_id, chunk_id: entity["text"]

        with (
            patch("app.services.indexing_service.settings") as mock_settings,
            patch("app.services.indexing_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.indexing_service.get_graph_store", return_value=mock_store),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"

            svc = IndexingService(session)
            await svc.extract_graph_data(doc_id)

    # extract_entities should be called once per chunk
    assert mock_llm.extract_entities.call_count > 0
    # entities should be stored
    assert mock_store.add_entity.call_count > 0


@pytest.mark.asyncio
async def test_extract_graph_data_graph_store_unavailable(tmp_path):
    """If graph store raises on init, extraction is skipped gracefully."""
    from tests.conftest import TestSessionFactory

    from app.services.indexing_service import IndexingService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        mock_llm = AsyncMock()

        with (
            patch("app.services.indexing_service.settings") as mock_settings,
            patch("app.services.indexing_service.get_llm_provider", return_value=mock_llm),
            patch(
                "app.services.indexing_service.get_graph_store",
                side_effect=ConnectionError("Neo4j unavailable"),
            ),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"

            svc = IndexingService(session)
            # Should NOT raise
            await svc.extract_graph_data(doc_id)

    mock_llm.extract_entities.assert_not_called()


@pytest.mark.asyncio
async def test_extract_graph_data_chunk_timeout(tmp_path):
    """A per-chunk timeout skips that chunk but continues with remaining chunks."""
    import asyncio

    from tests.conftest import TestSessionFactory

    from app.services.indexing_service import IndexingService

    long_content = "Enterprise AI. " * 500  # ensure multiple chunks
    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path, content=long_content)

        call_count = {"n": 0}

        async def slow_extract(text):
            call_count["n"] += 1
            if call_count["n"] == 1:
                raise asyncio.TimeoutError()
            return _fake_extraction()

        mock_llm = AsyncMock()
        mock_llm.extract_entities.side_effect = slow_extract
        mock_store = AsyncMock()
        mock_store.add_entity.side_effect = lambda entity, doc_id, chunk_id: entity["text"]

        with (
            patch("app.services.indexing_service.settings") as mock_settings,
            patch("app.services.indexing_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.indexing_service.get_graph_store", return_value=mock_store),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"

            svc = IndexingService(session)
            # Should NOT raise even though first chunk times out
            await svc.extract_graph_data(doc_id)

    # First chunk timed out, subsequent chunks produced entities
    assert mock_store.add_entity.call_count > 0


@pytest.mark.asyncio
async def test_extract_graph_data_no_chunks(tmp_path):
    """Document with no chunks produces no graph calls."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.services.indexing_service import IndexingService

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

        mock_llm = AsyncMock()
        mock_store = AsyncMock()

        with (
            patch("app.services.indexing_service.settings") as mock_settings,
            patch("app.services.indexing_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.indexing_service.get_graph_store", return_value=mock_store),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"

            svc = IndexingService(session)
            await svc.extract_graph_data(doc.id)

    mock_llm.extract_entities.assert_not_called()
    mock_store.add_entity.assert_not_called()


# ── DocumentService graph methods ─────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_document_entities_not_found():
    from tests.conftest import TestSessionFactory

    from app.core.exceptions import NotFoundException
    from app.services.document_service import DocumentService

    async with TestSessionFactory() as session:
        svc = DocumentService(session)
        with pytest.raises(NotFoundException):
            await svc.get_document_entities("nonexistent-id")


@pytest.mark.asyncio
async def test_get_document_relationships_not_found():
    from tests.conftest import TestSessionFactory

    from app.core.exceptions import NotFoundException
    from app.services.document_service import DocumentService

    async with TestSessionFactory() as session:
        svc = DocumentService(session)
        with pytest.raises(NotFoundException):
            await svc.get_document_relationships("nonexistent-id")


@pytest.mark.asyncio
async def test_get_document_entities_returns_graph_data(tmp_path):
    """get_document_entities calls graph store and returns mapped response."""
    from tests.conftest import TestSessionFactory

    from app.services.document_service import DocumentService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        fake_entities = [
            {"text": "Alice", "type": "person", "chunk_id": "c1", "document_ids": [doc_id]},
            {"text": "Acme", "type": "organization", "chunk_id": "c1", "document_ids": [doc_id]},
        ]
        mock_store = AsyncMock()
        mock_store.get_document_entities.return_value = fake_entities

        with patch("app.services.document_service.get_graph_store", return_value=mock_store):
            svc = DocumentService(session)
            resp = await svc.get_document_entities(doc_id)

    assert resp.document_id == doc_id
    assert resp.total == 2
    assert resp.entities[0].text == "Alice"


@pytest.mark.asyncio
async def test_get_document_relationships_returns_graph_data(tmp_path):
    """get_document_relationships calls graph store and returns mapped response."""
    from tests.conftest import TestSessionFactory

    from app.services.document_service import DocumentService

    async with TestSessionFactory() as session:
        doc_id = await _make_processed_doc(session, tmp_path)

        fake_rels = [
            {"source": "Alice", "relationship_type": "AUTHORED_BY", "target": "Acme"}
        ]
        mock_store = AsyncMock()
        mock_store.get_document_relationships.return_value = fake_rels

        with patch(
            "app.services.document_service.get_graph_store", return_value=mock_store
        ):
            svc = DocumentService(session)
            resp = await svc.get_document_relationships(doc_id)

    assert resp.document_id == doc_id
    assert resp.total == 1
    assert resp.relationships[0].source == "Alice"
    assert resp.relationships[0].relationship_type == "AUTHORED_BY"


# ── GET /{document_id}/entities endpoint ─────────────────────────────────────


@pytest.mark.asyncio
async def test_entities_endpoint_404(client):
    """Returns 404 for a nonexistent document."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": "admin7@test.com", "password": "securepass123", "role": "admin"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin7@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    r = await client.get("/api/v1/documents/nonexistent-id/entities", headers=headers)
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_relationships_endpoint_404(client):
    """Returns 404 for a nonexistent document."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": "admin8@test.com", "password": "securepass123", "role": "admin"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin8@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    r = await client.get("/api/v1/documents/nonexistent-id/relationships", headers=headers)
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_entities_endpoint_with_mock_graph(client):
    """Entities endpoint returns 200 with correct schema when graph store is mocked."""
    import io

    await client.post(
        "/api/v1/auth/register",
        json={"email": "admin9@test.com", "password": "securepass123", "role": "admin"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin9@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    upload = await client.post(
        "/api/v1/documents/upload",
        files=[("files", ("note.txt", io.BytesIO(b"Hello world"), "text/plain"))],
        headers=headers,
    )
    doc_id = upload.json()[0]["id"]

    mock_store = AsyncMock()
    mock_store.get_document_entities.return_value = [
        {"text": "Alice", "type": "person", "chunk_id": "c1", "document_ids": [doc_id]}
    ]

    with patch("app.services.document_service.get_graph_store", return_value=mock_store):
        r = await client.get(f"/api/v1/documents/{doc_id}/entities", headers=headers)

    assert r.status_code == 200
    data = r.json()
    assert data["document_id"] == doc_id
    assert "total" in data
    assert "entities" in data
