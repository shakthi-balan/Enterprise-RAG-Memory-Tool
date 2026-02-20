"""Tests for document management endpoints — upload, list, get, delete."""

import io

import pytest


# ── Helpers ────────────────────────────────────────────────────────────

async def register_and_login(client, email="admin@test.com", role="admin"):
    """Register a user and return the auth header."""
    await client.post("/api/v1/auth/register", json={
        "email": email, "password": "securepass123", "role": role,
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": email, "password": "securepass123",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def make_file(filename="test.pdf", content=b"fake pdf content"):
    """Create an in-memory upload file."""
    return ("files", (filename, io.BytesIO(content), "application/octet-stream"))


# ── Upload ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_upload_single_file(client):
    headers = await register_and_login(client)
    response = await client.post(
        "/api/v1/documents/upload",
        files=[make_file("contract.pdf")],
        headers=headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert len(data) == 1
    assert data[0]["original_filename"] == "contract.pdf"
    assert data[0]["file_type"] == ".pdf"
    assert data[0]["status"] == "uploaded"


@pytest.mark.asyncio
async def test_upload_multiple_files(client):
    headers = await register_and_login(client)
    response = await client.post(
        "/api/v1/documents/upload",
        files=[
            make_file("doc1.pdf"),
            make_file("doc2.docx"),
            make_file("doc3.txt"),
        ],
        headers=headers,
    )
    assert response.status_code == 201
    assert len(response.json()) == 3


@pytest.mark.asyncio
async def test_upload_xlsx_and_pptx(client):
    headers = await register_and_login(client)
    response = await client.post(
        "/api/v1/documents/upload",
        files=[
            make_file("data.xlsx"),
            make_file("slides.pptx"),
        ],
        headers=headers,
    )
    assert response.status_code == 201
    types = [d["file_type"] for d in response.json()]
    assert ".xlsx" in types
    assert ".pptx" in types


@pytest.mark.asyncio
async def test_upload_invalid_file_type(client):
    headers = await register_and_login(client)
    response = await client.post(
        "/api/v1/documents/upload",
        files=[make_file("malware.exe")],
        headers=headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_requires_admin(client):
    headers = await register_and_login(client, email="user@test.com", role="user")
    response = await client.post(
        "/api/v1/documents/upload",
        files=[make_file("test.pdf")],
        headers=headers,
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_upload_requires_auth(client):
    response = await client.post(
        "/api/v1/documents/upload",
        files=[make_file("test.pdf")],
    )
    assert response.status_code == 403


# ── List ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_documents_empty(client):
    headers = await register_and_login(client)
    response = await client.get("/api/v1/documents", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_list_documents_after_upload(client):
    headers = await register_and_login(client)
    await client.post(
        "/api/v1/documents/upload",
        files=[make_file("a.pdf"), make_file("b.txt")],
        headers=headers,
    )
    response = await client.get("/api/v1/documents", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_list_documents_pagination(client):
    headers = await register_and_login(client)
    await client.post(
        "/api/v1/documents/upload",
        files=[make_file(f"doc{i}.pdf") for i in range(5)],
        headers=headers,
    )
    response = await client.get(
        "/api/v1/documents?page=1&per_page=2", headers=headers
    )
    data = response.json()
    assert len(data["items"]) == 2
    assert data["total"] == 5
    assert data["page"] == 1
    assert data["per_page"] == 2


@pytest.mark.asyncio
async def test_list_documents_filter_by_file_type(client):
    headers = await register_and_login(client)
    await client.post(
        "/api/v1/documents/upload",
        files=[make_file("a.pdf"), make_file("b.txt")],
        headers=headers,
    )
    response = await client.get(
        "/api/v1/documents?file_type=.pdf", headers=headers
    )
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["file_type"] == ".pdf"


# ── Get ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_document_detail(client):
    headers = await register_and_login(client)
    upload_resp = await client.post(
        "/api/v1/documents/upload",
        files=[make_file("contract.pdf")],
        headers=headers,
    )
    doc_id = upload_resp.json()[0]["id"]

    response = await client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == doc_id
    assert data["original_filename"] == "contract.pdf"
    assert "chunk_count" in data
    assert "embedding_status" in data


@pytest.mark.asyncio
async def test_get_document_not_found(client):
    headers = await register_and_login(client)
    response = await client.get(
        "/api/v1/documents/nonexistent-id", headers=headers
    )
    assert response.status_code == 404


# ── Status ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_document_status(client):
    headers = await register_and_login(client)
    upload_resp = await client.post(
        "/api/v1/documents/upload",
        files=[make_file("report.docx")],
        headers=headers,
    )
    doc_id = upload_resp.json()[0]["id"]

    response = await client.get(
        f"/api/v1/documents/{doc_id}/status", headers=headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "uploaded"
    assert "chunks_processed" in data
    assert "embeddings_done" in data


# ── Delete ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_delete_document(client):
    headers = await register_and_login(client)
    upload_resp = await client.post(
        "/api/v1/documents/upload",
        files=[make_file("to_delete.pdf")],
        headers=headers,
    )
    doc_id = upload_resp.json()[0]["id"]

    response = await client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Document deleted successfully"

    # Verify it's gone
    get_resp = await client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_document_not_found(client):
    headers = await register_and_login(client)
    response = await client.delete("/api/v1/documents/nonexistent-id", headers=headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_requires_admin(client):
    admin_headers = await register_and_login(client, email="admin@test.com", role="admin")
    user_headers = await register_and_login(client, email="user@test.com", role="user")

    upload_resp = await client.post(
        "/api/v1/documents/upload",
        files=[make_file("test.pdf")],
        headers=admin_headers,
    )
    doc_id = upload_resp.json()[0]["id"]

    response = await client.delete(f"/api/v1/documents/{doc_id}", headers=user_headers)
    assert response.status_code == 403
