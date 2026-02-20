# Backend Testing Manual — Milestones 1–7

End-to-end Postman guide using real data, real API keys, and live services.
Work through the sections in order — each section depends on results from the previous one.

---

## 1. Prerequisites & Environment Setup

### 1.1 Services you need running

| Service | Required for | How to start |
|---------|-------------|--------------|
| **FastAPI backend** | Everything | See §1.3 |
| **Chroma** (embedded, local) | Embeddings storage | Auto-starts with FastAPI (no separate process) |
| **Neo4j** | Entity/graph endpoints (M6) | Docker — see §1.2 |
| **OpenAI API** | Embeddings, completions, entity extraction | API key in `.env` |
| **Pinecone** (optional) | Alternative to Chroma | API key in `.env` + change provider |

### 1.2 Start Neo4j (Docker)

```bash
# From the project root (Ent_Mem_2/)
docker compose up neo4j -d

# Wait ~20s then verify Neo4j browser is up:
# http://localhost:7474  (login: neo4j / password)
```

> **Note:** If you don't want Neo4j right now, the backend still runs fine — graph endpoints will return errors, but auth/documents/query work without it.

### 1.3 Configure `.env`

```bash
cd Backend
cp .env.example .env
```

Edit `.env` with your real values:

```env
# ── Required for Milestones 5, 6, 7 ──────────────────────────────────────────
OPENAI_API_KEY=sk-proj-...            # Your real OpenAI key
OPENAI_EMBEDDING_MODEL=text-embedding-3-large
OPENAI_COMPLETION_MODEL=gpt-4o

# ── Vector store — pick ONE ───────────────────────────────────────────────────
# Option A: Chroma (local, no extra account needed) — RECOMMENDED for local dev
VECTOR_STORE_PROVIDER=chroma
CHROMA_PERSIST_DIR=./chroma_data

# Option B: Pinecone (cloud)
# VECTOR_STORE_PROVIDER=pinecone
# PINECONE_API_KEY=pcsk-...           # From https://app.pinecone.io → API Keys
# PINECONE_INDEX_NAME=enterprise-memory
# PINECONE_ENVIRONMENT=us-east-1      # Match your Pinecone index region

# ── Graph DB ──────────────────────────────────────────────────────────────────
GRAPH_STORE_PROVIDER=neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password              # Matches docker-compose NEO4J_AUTH

# ── Auth ──────────────────────────────────────────────────────────────────────
JWT_SECRET_KEY=any-long-random-string-here
SECRET_KEY=another-random-string

# ── Everything else can stay as-is from .env.example ─────────────────────────
```

**If using Pinecone:** create an index named `enterprise-memory` in the Pinecone console with:
- Dimensions: **3072** (text-embedding-3-large output size)
- Metric: **cosine**

### 1.4 Start the backend

```bash
cd Backend

# First time only: run database migration
.venv/bin/alembic upgrade head

# Start the server
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Server runs at `http://localhost:8000`.
Interactive API docs: `http://localhost:8000/docs`

---

## 2. Postman Setup

1. Create a new Collection called **Enterprise AI Memory Tool**
2. Add a **Collection Variable**: `base_url` = `http://localhost:8000/api/v1`
3. Add two more variables you'll fill in as you go:
   - `admin_token` — set after admin login
   - `user_token` — set after user login
   - `doc_id` — set after document upload
4. Use `{{base_url}}` in all request URLs.

> **Tip:** After each login request, run this in the **Tests** tab to auto-capture the token:
> ```javascript
> const r = pm.response.json();
> pm.collectionVariables.set("admin_token", r.access_token);
> ```

---

## 3. Health Check (Milestone 1)

### 3.1 System health

| Field | Value |
|-------|-------|
| Method | `GET` |
| URL | `{{base_url}}/health` |
| Auth | None |

**Expected response (200):**
```json
{
  "status": "healthy",
  "uptime_seconds": 12,
  "components": {
    "database": "connected",
    "vector_store": "connected",
    "graph_db": "connected"
  }
}
```

**What to check:**
- `database` must be `connected`. If not: migration hasn't run (`alembic upgrade head`).
- `vector_store` must be `connected`. If Chroma: directory `./chroma_data` must be writable.
- `graph_db` will be `disconnected` if Neo4j isn't running — that's fine for now.
- If `status` is `degraded` but `database` is `connected`, the app still works.

---

## 4. Authentication (Milestone 2)

### 4.1 Register an admin user

| Field | Value |
|-------|-------|
| Method | `POST` |
| URL | `{{base_url}}/auth/register` |
| Body (JSON) | `{"email": "admin@company.com", "password": "AdminPass123!", "role": "admin"}` |

**Expected (201):**
```json
{
  "id": "...",
  "email": "admin@company.com",
  "role": "admin",
  "is_active": true
}
```

### 4.2 Register a regular user

| Field | Value |
|-------|-------|
| Method | `POST` |
| URL | `{{base_url}}/auth/register` |
| Body (JSON) | `{"email": "alice@company.com", "password": "UserPass456!", "role": "user"}` |

### 4.3 Admin login → capture token

| Field | Value |
|-------|-------|
| Method | `POST` |
| URL | `{{base_url}}/auth/login` |
| Body (JSON) | `{"email": "admin@company.com", "password": "AdminPass123!"}` |

**Expected (200):**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

Copy `access_token` into Collection Variable `admin_token`.


`admin_token` = "pcsk_6nQtik_89VddY9iLSB7DPuzR4zsv6ejannkxRjM1r5eyzKPcB675CdKNiGg54Ye3KYABYp"
### 4.4 User login → capture token

Same as above with alice's credentials. Save as `user_token`.

### 4.5 Get current user profile

| Field | Value |
|-------|-------|
| Method | `GET` |
| URL | `{{base_url}}/auth/me` |
| Auth | Bearer `{{admin_token}}`|

**Expected (200):** Returns your admin user object.

**Error tests to run:**
- Call `/auth/me` with no token → expect **403**
- Call `/auth/me` with `Bearer invalid-token` → expect **401**

---

## 5. Document Upload & Processing (Milestones 3–5)

> **These tests need your `OPENAI_API_KEY` to be set** for embeddings to generate.
> Upload a real PDF or DOCX — the more text, the better the query results later.

### 5.1 Upload a document (admin only)

| Field | Value |
|-------|-------|
| Method | `POST` |
| URL | `{{base_url}}/documents/upload` |
| Auth | Bearer `{{admin_token}}` |
| Body | `form-data`, key = `files`, type = **File**, value = select a real PDF or DOCX |

**Expected (201):**
```json
[
  {
    "id": "abc123...",
    "filename": "a8f2...pdf",
    "original_filename": "quarterly_report.pdf",
    "file_type": ".pdf",
    "file_size": 245760,
    "status": "uploaded",
    "uploaded_by": "...",
    "created_at": "..."
  }
]
```

Save the `id` value into Collection Variable `doc_id`.

> **Multi-file upload:** Add multiple `files` keys in the same form-data body.

### 5.2 Check processing status

Wait ~5 seconds (background task is running), then:

| Field | Value |
|-------|-------|
| Method | `GET` |
| URL | `{{base_url}}/documents/{{doc_id}}/status` |
| Auth | Bearer `{{admin_token}}` |

**Expected:**
```json
{
  "status": "processed",
  "chunks_processed": 24,
  "chunks_total": 24,
  "embeddings_done": true,
  "graph_done": false
}
```

**What to check:**
- `status` should be `processed` (not `processing` or `failed`)
- `chunks_processed` > 0 — confirms text extraction worked
- `embeddings_done: true` — confirms OpenAI embeddings ran (requires valid `OPENAI_API_KEY`)
- If `embeddings_done: false` after 30s: check server logs for OpenAI errors

### 5.3 List documents

| Field | Value |
|-------|-------|
| Method | `GET` |
| URL | `{{base_url}}/documents?page=1&per_page=10` |
| Auth | Bearer `{{user_token}}` |

**Expected (200):**
```json
{
  "items": [...],
  "total": 1,
  "page": 1,
  "per_page": 10
}
```

**Filter tests:**
- `?status=processed` — only processed documents
- `?file_type=.pdf` — only PDFs
- `?status=failed` — should be empty if upload was clean

### 5.4 Get document detail

| Field | Value |
|-------|-------|
| Method | `GET` |
| URL | `{{base_url}}/documents/{{doc_id}}` |
| Auth | Bearer `{{user_token}}` |

**Expected (200):**
```json
{
  "id": "...",
  "original_filename": "quarterly_report.pdf",
  "status": "processed",
  "chunk_count": 24,
  "embedding_status": "pending",
  "graph_status": "pending"
}
```

### 5.5 Embedding status

| Field | Value |
|-------|-------|
| Method | `GET` |
| URL | `{{base_url}}/documents/{{doc_id}}/embeddings/status` |
| Auth | Bearer `{{user_token}}` |

**Expected (200):**
```json
{
  "document_id": "...",
  "total_chunks": 24,
  "embedded_chunks": 24,
  "failed_chunks": 0,
  "pending_chunks": 0,
  "status": "completed"
}
```

**What to check:**
- `status` = `completed` means all chunks have vectors in the store
- `failed_chunks` > 0 means some OpenAI embedding calls failed — check logs
- `status` = `pending` after 60s means `OPENAI_API_KEY` is blank or invalid

### 5.6 Error: upload invalid file type

| Field | Value |
|-------|-------|
| Method | `POST` |
| URL | `{{base_url}}/documents/upload` |
| Auth | Bearer `{{admin_token}}` |
| Body | Upload a `.mp4` or `.zip` file |

**Expected (400):** `{"detail": "Unsupported file type '.mp4'. Allowed: ..."}`

### 5.7 Error: upload as regular user

| Field | Value |
|-------|-------|
| Method | `POST` |
| URL | `{{base_url}}/documents/upload` |
| Auth | Bearer `{{user_token}}` |
| Body | Any file |

**Expected (403):** `{"detail": "Admin access required"}`

### 5.8 Delete document (cleanup — run at end)

| Field | Value |
|-------|-------|
| Method | `DELETE` |
| URL | `{{base_url}}/documents/{{doc_id}}` |
| Auth | Bearer `{{admin_token}}` |

**Expected (200):** `{"message": "Document deleted successfully"}`

> **Do this last.** Deleting cascades: file on disk, chunks in DB, embeddings in Chroma/Pinecone, graph nodes in Neo4j.

---

## 6. Graph DB — Entities & Relationships (Milestone 6)

> **Requires:** Neo4j running + `OPENAI_API_KEY` set.
> Upload a content-rich document (company reports, research papers work well).
> Entity extraction runs as Phase 3 of the background pipeline — give it 30–60s.

### 6.1 Get entities from document

| Field | Value |
|-------|-------|
| Method | `GET` |
| URL | `{{base_url}}/documents/{{doc_id}}/entities` |
| Auth | Bearer `{{user_token}}` |

**Expected (200):**
```json
{
  "document_id": "...",
  "total": 18,
  "entities": [
    {"text": "Acme Corporation", "type": "organization", "chunk_id": "...", "document_ids": ["..."]},
    {"text": "John Smith", "type": "person", "chunk_id": "...", "document_ids": ["..."]},
    {"text": "Q3 2024", "type": "date", "chunk_id": "...", "document_ids": ["..."]}
  ]
}
```

**What to check:**
- `total` > 0 for any document with meaningful text
- Entity types: `person`, `organization`, `location`, `date`, `concept`, `technology`, `product`
- If `total` = 0 and Neo4j is running: graph extraction may have timed out — check logs for `"Graph extraction complete"` message
- If you get a 500: Neo4j isn't running (start it with `docker compose up neo4j -d`)

### 6.2 Get relationships from document

| Field | Value |
|-------|-------|
| Method | `GET` |
| URL | `{{base_url}}/documents/{{doc_id}}/relationships` |
| Auth | Bearer `{{user_token}}` |

**Expected (200):**
```json
{
  "document_id": "...",
  "total": 7,
  "relationships": [
    {"source": "John Smith", "relationship_type": "AUTHORED_BY", "target": "Acme Corporation"},
    {"source": "Q3 2024 Report", "relationship_type": "CITES", "target": "Annual Revenue"}
  ]
}
```

### 6.3 Browse graph in Neo4j browser

Open `http://localhost:7474` in a browser (login: `neo4j` / `password`) and run:

```cypher
// See all entities from your document
MATCH (e:Entity) RETURN e LIMIT 50

// See all relationships
MATCH (s:Entity)-[r]->(t:Entity) RETURN s, r, t LIMIT 50

// Find all entities of type 'person'
MATCH (e:Entity {type: 'person'}) RETURN e
```

---

## 7. RAG Query Engine (Milestone 7)

> **Requires:** At least one document fully processed with `embeddings_done: true`.
> If no documents are embedded, all queries return "could not find relevant information".



### 7.1 Basic query

| Field | Value |
|-------|-------|
| Method | `POST` |
| URL | `{{base_url}}/query` |
| Auth | Bearer `{{user_token}}` |
| Body (JSON) | `{"question": "What are the key findings in the uploaded report?"}` |

**Expected (200):**
```json
{
  "answer": "The key findings include...",
  "citations": [
    {
      "document_id": "...",
      "document_name": "quarterly_report.pdf",
      "page": 3,
      "excerpt": "Revenue grew by 24% year-on-year...",
      "relevance_score": 0.8912,
      "chunk_id": "..."
    }
  ],
  "confidence": "high",
  "conversation_id": null,
  "message_id": "..."
}
```

**What to check:**
- `answer` is coherent and relevant (not "could not find information")
- `citations` contains real document names (not UUIDs)
- `confidence` matches the number of unique source documents:
  - `high` = 3+ unique docs cited
  - `medium` = 2 unique docs
  - `low` = 0–1 unique docs (expected if only one document uploaded)
- `relevance_score` > 0.7 for a good match
- `message_id` is always present (new UUID per query)

### 7.2 Query with specific question

Use questions that match content actually in your uploaded document. Examples:

- `"Who are the key stakeholders mentioned?"` → tests entity-related retrieval
- `"What is the financial performance summary?"` → tests fact retrieval
- `"List all dates mentioned in the document."` → tests metadata extraction

### 7.3 Query returns "no information" for off-topic question

| Body | `{"question": "What is the weather in Paris today?"}` |

**Expected:** `answer` contains "could not find relevant information", `citations` = `[]`, `confidence` = `"low"`

### 7.4 Streaming query

| Field | Value |
|-------|-------|
| Method | `POST` |
| URL | `{{base_url}}/query/stream` |
| Auth | Bearer `{{user_token}}` |
| Body (JSON) | `{"question": "Summarise the main points of the report."}` |

**Expected:** Response with `Content-Type: text/event-stream` containing:
```
data: {"type": "token", "data": "The"}
data: {"type": "token", "data": " main"}
data: {"type": "token", "data": " points"}
...
data: {"type": "citation", "data": "{\"document_id\":\"...\",\"document_name\":\"...\",...}"}
data: {"type": "done", "data": ""}
```

> **Tip:** In Postman, click **Send** and watch the response body stream in real-time. The `token` events build the answer word-by-word; `citation` events arrive after the full answer.

### 7.5 Error: query without API key configured

To test this: temporarily blank out `OPENAI_API_KEY` in `.env`, restart the server, then:

**Expected (400):** `{"detail": "Query engine is not available: OPENAI_API_KEY is not configured."}`

### 7.6 Error: question too short

| Body | `{"question": "Hi"}` (2 chars) |

**Expected (422):** Pydantic validation error — question must be at least 3 characters.

### 7.7 Error: query as unauthenticated user

No `Authorization` header.

**Expected (403):** `{"detail": "Not authenticated"}`

---

## 8. Full End-to-End Flow (Recommended Postman Run Order)

Run these requests in sequence as a complete smoke test:

```
1.  GET  /health                          → status: healthy
2.  POST /auth/register (admin)           → 201
3.  POST /auth/register (user)            → 201
4.  POST /auth/login (admin)              → capture admin_token
5.  POST /auth/login (user)               → capture user_token
6.  GET  /auth/me                         → admin profile
7.  POST /documents/upload                → capture doc_id (use real PDF)
8.  GET  /documents                       → list shows 1 doc
9.  GET  /documents/{{doc_id}}            → status: uploaded or processing
10. [wait 10s]
11. GET  /documents/{{doc_id}}/status     → status: processed, embeddings_done: true
12. GET  /documents/{{doc_id}}/embeddings/status  → status: completed
13. GET  /documents/{{doc_id}}/entities   → total > 0 (requires Neo4j)
14. GET  /documents/{{doc_id}}/relationships      → total > 0 (requires Neo4j)
15. POST /query                           → answer + citations
16. POST /query/stream                    → streaming answer
17. DELETE /documents/{{doc_id}}          → cleanup
18. GET  /documents                       → list is now empty
```

---

## 9. Expected Timings

| Operation | Typical time |
|-----------|-------------|
| File upload + DB record | < 1s |
| Text extraction + chunking | 1–5s (depends on file size) |
| Embedding generation (OpenAI) | 2–10s for 10–50 chunks |
| Entity extraction (OpenAI, per chunk) | 5–30s total (10s timeout per chunk) |
| Query (embed + search + LLM) | 3–8s |
| Streaming query (first token) | 1–2s |

---

## 10. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `embeddings_done: false` after 60s | Invalid or missing `OPENAI_API_KEY` | Check `.env`, restart server |
| `status: failed` on document | Corrupted file or unsupported content | Check server logs for error_message |
| Query answer is "could not find..." | Embeddings not generated yet | Check embedding status first (step 12 above) |
| `/entities` returns 500 | Neo4j not running | `docker compose up neo4j -d`, wait 20s |
| Vector store disconnected in `/health` | Chroma dir permissions | `mkdir -p Backend/chroma_data && chmod 755 Backend/chroma_data` |
| JWT expired | Token is 24h by default | Re-login to get a new token |
| Pinecone 404 | Index doesn't exist or wrong name | Create index in Pinecone console: 3072 dims, cosine |
| Pinecone region mismatch | `PINECONE_ENVIRONMENT` wrong | Match the region of your Pinecone index |

---

## 11. API Keys Summary

| Key | Where to get it | Required for |
|-----|-----------------|-------------|
| `OPENAI_API_KEY` | https://platform.openai.com/api-keys | Embeddings (M5), Entity extraction (M6), Query answers (M7) |
| `PINECONE_API_KEY` | https://app.pinecone.io → API Keys | Only if `VECTOR_STORE_PROVIDER=pinecone` |
| Neo4j password | Set in `docker-compose.yml` (`NEO4J_AUTH`) | Graph endpoints (M6) — default is `password` |

**Chroma requires no API key** — it stores vectors locally in `./chroma_data/`.

---

## 12. Test Files to Upload

Use real documents with varied content for best results:

| File type | Good sources |
|-----------|-------------|
| **PDF** | Annual reports, research papers, product specs |
| **DOCX** | Policy documents, meeting notes, technical specs |
| **TXT** | Plain text articles, release notes, log summaries |
| **XLSX** | Financial tables, data exports (text in cells is extracted) |
| **PPTX** | Slide decks with speaker notes |

> Aim for documents with **5–50 pages** — small enough to process in < 30s, large enough to produce useful query results and multiple entities.
