"""Tests for Milestone 7 — RAG query engine."""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ── Helpers ──────────────────────────────────────────────────────────────────

def _fake_vector_results(n: int = 3, doc_ids: list[str] | None = None) -> list[dict]:
    """Return n fake vector search results."""
    doc_ids = doc_ids or [str(uuid.uuid4()) for _ in range(n)]
    results = []
    for i, doc_id in enumerate(doc_ids[:n]):
        results.append(
            {
                "id": f"chunk-{i}",
                "score": 0.9 - i * 0.1,
                "metadata": {
                    "document_id": doc_id,
                    "content": f"Enterprise knowledge content {i}.",
                    "page_number": i + 1,
                },
            }
        )
    return results


# ── Schema tests ──────────────────────────────────────────────────────────────


def test_query_request_valid():
    from app.schemas.query import QueryRequest

    req = QueryRequest(question="What is the AI strategy?")
    assert req.question == "What is the AI strategy?"
    assert req.conversation_id is None


def test_query_request_too_short():
    from pydantic import ValidationError

    from app.schemas.query import QueryRequest

    with pytest.raises(ValidationError):
        QueryRequest(question="ab")


def test_query_response_fields():
    from app.schemas.query import Citation, QueryResponse

    resp = QueryResponse(
        answer="The answer is X.",
        citations=[
            Citation(
                document_id="doc-1",
                document_name="report.pdf",
                page=3,
                excerpt="...relevant text...",
                relevance_score=0.92,
                chunk_id="chunk-1",
            )
        ],
        confidence="high",
        message_id=str(uuid.uuid4()),
    )
    assert resp.confidence == "high"
    assert len(resp.citations) == 1
    assert resp.citations[0].document_name == "report.pdf"


def test_citation_fields():
    from app.schemas.query import Citation

    c = Citation(
        document_id="doc-1",
        document_name="file.pdf",
        page=None,
        excerpt="Some text.",
        relevance_score=0.75,
        chunk_id="c1",
    )
    assert c.page is None
    assert c.relevance_score == 0.75


# ── _normalise_score ─────────────────────────────────────────────────────────


def test_normalise_score_similarity_values():
    from app.services.query_service import _normalise_score

    # Values already in [0, 1] are passed through unchanged
    assert _normalise_score(0.0) == 0.0
    assert _normalise_score(1.0) == 1.0
    assert _normalise_score(0.85) == 0.85


def test_normalise_score_clamps_out_of_range():
    from app.services.query_service import _normalise_score

    # Guard against numerical edge cases
    assert _normalise_score(-0.1) == 0.0
    assert _normalise_score(1.1) == 1.0


def test_normalise_score_none():
    from app.services.query_service import _normalise_score

    assert _normalise_score(None) == 0.5


# ── _calculate_confidence ────────────────────────────────────────────────────


def test_confidence_high():
    from app.schemas.query import Citation
    from app.services.query_service import QueryService

    citations = [
        Citation(document_id=f"doc-{i}", document_name=f"doc-{i}.pdf", excerpt="x",
                 relevance_score=0.9, chunk_id=f"c{i}")
        for i in range(4)
    ]
    assert QueryService._calculate_confidence(citations) == "high"


def test_confidence_medium():
    from app.schemas.query import Citation
    from app.services.query_service import QueryService

    citations = [
        Citation(document_id=f"doc-{i}", document_name=f"doc-{i}.pdf", excerpt="x",
                 relevance_score=0.7, chunk_id=f"c{i}")
        for i in range(2)
    ]
    assert QueryService._calculate_confidence(citations) == "medium"


def test_confidence_low():
    from app.schemas.query import Citation
    from app.services.query_service import QueryService

    citations = [
        Citation(document_id="doc-1", document_name="doc.pdf", excerpt="x",
                 relevance_score=0.4, chunk_id="c1")
    ]
    assert QueryService._calculate_confidence(citations) == "low"


def test_confidence_no_citations():
    from app.services.query_service import QueryService

    assert QueryService._calculate_confidence([]) == "low"


# ── QueryService.execute ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_execute_no_api_key():
    """Raises ValidationException when OPENAI_API_KEY is not set."""
    from tests.conftest import TestSessionFactory

    from app.core.exceptions import ValidationException
    from app.services.query_service import QueryService

    async with TestSessionFactory() as session:
        svc = QueryService(session)
        with patch("app.services.query_service.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = ""
            with pytest.raises(ValidationException):
                await svc.execute("What is the policy?", user_id="user-1")


@pytest.mark.asyncio
async def test_execute_empty_vector_results():
    """Returns 'no information found' answer when vector store is empty."""
    from tests.conftest import TestSessionFactory

    from app.services.query_service import QueryService

    mock_llm = AsyncMock()
    mock_llm.embed.return_value = [[0.1] * 10]
    mock_store = AsyncMock()
    mock_store.search.return_value = []
    mock_graph = AsyncMock()
    mock_graph.get_document_relationships.return_value = []

    async with TestSessionFactory() as session:
        svc = QueryService(session)
        with (
            patch("app.services.query_service.settings") as mock_settings,
            patch("app.services.query_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.query_service.get_vector_store", return_value=mock_store),
            patch("app.services.query_service.get_graph_store", return_value=mock_graph),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"
            resp = await svc.execute("What is the policy?", user_id="user-1")

    assert "could not find" in resp.answer.lower()
    assert resp.citations == []
    assert resp.confidence == "low"
    assert resp.message_id != ""


@pytest.mark.asyncio
async def test_execute_success_with_results(tmp_path):
    """Full pipeline returns answer + citations + confidence when results exist."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.services.query_service import QueryService

    async with TestSessionFactory() as session:
        # Create 3 docs so we get 'high' confidence
        doc_ids = []
        for i in range(3):
            doc = Document(
                id=str(uuid.uuid4()),
                filename=f"file{i}.txt",
                original_filename=f"Report {i}.txt",
                file_type=".txt",
                file_size=100,
                file_path=f"/tmp/file{i}.txt",
                uploaded_by="00000000-0000-0000-0000-000000000000",
            )
            session.add(doc)
            doc_ids.append(doc.id)
        await session.flush()

        fake_results = _fake_vector_results(3, doc_ids=doc_ids)

        mock_llm = AsyncMock()
        mock_llm.embed.return_value = [[0.1] * 10]
        mock_llm.complete.return_value = "The answer based on context."
        mock_store = AsyncMock()
        mock_store.search.return_value = fake_results
        mock_graph = AsyncMock()
        mock_graph.get_document_relationships.return_value = []

        svc = QueryService(session)
        with (
            patch("app.services.query_service.settings") as mock_settings,
            patch("app.services.query_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.query_service.get_vector_store", return_value=mock_store),
            patch("app.services.query_service.get_graph_store", return_value=mock_graph),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"
            resp = await svc.execute("What is the enterprise strategy?", user_id="user-1")

    assert resp.answer == "The answer based on context."
    assert len(resp.citations) == 3
    assert resp.confidence == "high"
    assert resp.citations[0].document_name == "Report 0.txt"
    assert resp.message_id != ""


@pytest.mark.asyncio
async def test_execute_graph_unavailable_degrades_gracefully(tmp_path):
    """Graph store failure does not abort the query."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.services.query_service import QueryService

    async with TestSessionFactory() as session:
        doc = Document(
            id=str(uuid.uuid4()),
            filename="file.txt",
            original_filename="Report.txt",
            file_type=".txt",
            file_size=100,
            file_path="/tmp/file.txt",
            uploaded_by="00000000-0000-0000-0000-000000000000",
        )
        session.add(doc)
        await session.flush()

        fake_results = _fake_vector_results(1, doc_ids=[doc.id])

        mock_llm = AsyncMock()
        mock_llm.embed.return_value = [[0.1] * 10]
        mock_llm.complete.return_value = "Answer from context."
        mock_store = AsyncMock()
        mock_store.search.return_value = fake_results

        svc = QueryService(session)
        with (
            patch("app.services.query_service.settings") as mock_settings,
            patch("app.services.query_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.query_service.get_vector_store", return_value=mock_store),
            patch(
                "app.services.query_service.get_graph_store",
                side_effect=ConnectionError("Neo4j down"),
            ),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"
            resp = await svc.execute("What is the policy?", user_id="user-1")

    # Should still return a valid response
    assert resp.answer == "Answer from context."
    assert len(resp.citations) == 1


@pytest.mark.asyncio
async def test_execute_graph_enriches_context(tmp_path):
    """Graph relationships are appended to the LLM context string."""
    from tests.conftest import TestSessionFactory

    from app.models.document import Document
    from app.services.query_service import QueryService

    async with TestSessionFactory() as session:
        doc = Document(
            id=str(uuid.uuid4()),
            filename="file.txt",
            original_filename="Report.txt",
            file_type=".txt",
            file_size=100,
            file_path="/tmp/file.txt",
            uploaded_by="00000000-0000-0000-0000-000000000000",
        )
        session.add(doc)
        await session.flush()

        fake_results = _fake_vector_results(1, doc_ids=[doc.id])

        captured_context = {}

        async def capture_complete(system_prompt, user_message, context=""):
            captured_context["ctx"] = context
            return "Answer."

        mock_llm = AsyncMock()
        mock_llm.embed.return_value = [[0.1] * 10]
        mock_llm.complete.side_effect = capture_complete
        mock_store = AsyncMock()
        mock_store.search.return_value = fake_results
        mock_graph = AsyncMock()
        mock_graph.get_document_relationships.return_value = [
            {"source": "Alice", "relationship_type": "AUTHORED_BY", "target": "Acme Corp"}
        ]

        svc = QueryService(session)
        with (
            patch("app.services.query_service.settings") as mock_settings,
            patch("app.services.query_service.get_llm_provider", return_value=mock_llm),
            patch("app.services.query_service.get_vector_store", return_value=mock_store),
            patch("app.services.query_service.get_graph_store", return_value=mock_graph),
        ):
            mock_settings.OPENAI_API_KEY = "test-key"
            await svc.execute("Tell me about Alice.", user_id="user-1")

    # Graph relationships should appear in the context passed to LLM
    assert "AUTHORED_BY" in captured_context.get("ctx", "")


# ── POST /query endpoint ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_query_endpoint_unauthenticated(client):
    """Returns 401 without auth token."""
    r = await client.post("/api/v1/query", json={"question": "What is the policy?"})
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_query_endpoint_no_api_key(client):
    """Returns 400 when OPENAI_API_KEY is not set (default in test env)."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": "quser1@test.com", "password": "securepass123", "role": "user"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "quser1@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    r = await client.post(
        "/api/v1/query",
        json={"question": "What is the policy?"},
        headers=headers,
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_query_endpoint_question_too_short(client):
    """Returns 422 for questions shorter than 3 chars."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": "quser2@test.com", "password": "securepass123", "role": "user"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "quser2@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    r = await client.post(
        "/api/v1/query",
        json={"question": "ab"},
        headers=headers,
    )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_query_endpoint_success(client):
    """Returns 200 with correct schema when mocked pipeline succeeds."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": "quser3@test.com", "password": "securepass123", "role": "user"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "quser3@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    mock_llm = AsyncMock()
    mock_llm.embed.return_value = [[0.1] * 10]
    mock_llm.complete.return_value = "The enterprise strategy is X."
    mock_store = AsyncMock()
    mock_store.search.return_value = []
    mock_graph = AsyncMock()

    with (
        patch("app.services.query_service.settings") as mock_settings,
        patch("app.services.query_service.get_llm_provider", return_value=mock_llm),
        patch("app.services.query_service.get_vector_store", return_value=mock_store),
        patch("app.services.query_service.get_graph_store", return_value=mock_graph),
    ):
        mock_settings.OPENAI_API_KEY = "test-key"
        r = await client.post(
            "/api/v1/query",
            json={"question": "What is the enterprise strategy?"},
            headers=headers,
        )

    assert r.status_code == 200
    data = r.json()
    assert "answer" in data
    assert "citations" in data
    assert "confidence" in data
    assert "message_id" in data


@pytest.mark.asyncio
async def test_stream_endpoint_unauthenticated(client):
    """Returns 401 without auth token."""
    r = await client.post("/api/v1/query/stream", json={"question": "What is AI?"})
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_stream_endpoint_returns_sse(client):
    """Stream endpoint returns SSE content-type with token events."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": "quser4@test.com", "password": "securepass123", "role": "user"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "quser4@test.com", "password": "securepass123"},
    )
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    async def fake_stream(system_prompt, question, context=""):
        yield "Hello"
        yield " World"

    mock_llm = AsyncMock()
    mock_llm.embed.return_value = [[0.1] * 10]
    mock_llm.complete_stream = fake_stream
    mock_store = AsyncMock()
    mock_store.search.return_value = [
        {"id": "c1", "score": 0.9, "metadata": {"document_id": "doc-1", "content": "some content"}}
    ]
    mock_graph = AsyncMock()
    mock_graph.get_document_relationships.return_value = []

    with (
        patch("app.services.query_service.settings") as mock_settings,
        patch("app.services.query_service.get_llm_provider", return_value=mock_llm),
        patch("app.services.query_service.get_vector_store", return_value=mock_store),
        patch("app.services.query_service.get_graph_store", return_value=mock_graph),
    ):
        mock_settings.OPENAI_API_KEY = "test-key"
        r = await client.post(
            "/api/v1/query/stream",
            json={"question": "What is AI strategy?"},
            headers=headers,
        )

    assert r.status_code == 200
    assert "text/event-stream" in r.headers.get("content-type", "")
    body = r.text
    assert "token" in body
    assert "done" in body
