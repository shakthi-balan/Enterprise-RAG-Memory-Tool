# Enterprise AI Memory Tool - Backend Milestones

## Development Approach
Build backend feature-by-feature, test each milestone via Postman before moving to the next.

---

## Milestone 1: Project Setup & Core Infrastructure
**Status:** Complete
**Goal:** FastAPI app boots, connects to SQLite, health check passes.

- [x] Monorepo structure created
- [x] FastAPI app with CORS, error handling, lifespan events
- [x] SQLAlchemy + SQLite setup (Alembic migrations)
- [x] Config management (pydantic-settings, .env)
- [x] Health check endpoint (`GET /api/v1/health`)
- [x] Logging setup
- [x] Docker Compose for local dev (Neo4j, backend)
- [x] Custom exception classes + global handlers
- [x] Test scaffolding (conftest.py, in-memory DB, async client)
- [x] Shared TypeScript types
- [x] 2/2 unit tests passing

**Postman Tests:** Health check returns 200.

---

## Milestone 2: Authentication & User Management
**Status:** Complete
**Goal:** Admin and users can register/login, JWT protects routes.

- [x] User model (id, email, hashed_password, role, created_at, updated_at, is_active)
- [x] `POST /api/v1/auth/register` — create user (admin/user roles)
- [x] `POST /api/v1/auth/login` — returns JWT (24hr expiry)
- [x] JWT middleware & dependency injection for protected routes (`get_current_user`, `require_admin`)
- [x] `GET /api/v1/auth/me` — returns current user profile
- [x] Password hashing (bcrypt via passlib)
- [x] Input validation (EmailStr, min password length, role enum)
- [x] 14/14 unit tests passing (12 auth + 2 health)

**Postman Tests:** Register, login, access protected route, expired token rejected.

---

## Milestone 3: Document Upload & Storage
**Status:** Complete
**Goal:** Admin uploads files, metadata stored in DB, files saved to disk.

- [x] Document model (id, filename, original_filename, file_type, file_size, file_path, status, error_message, uploaded_by, timestamps)
- [x] `POST /api/v1/documents/upload` — single/multi file upload (PDF, DOCX, TXT, XLSX, XLS, PPTX)
- [x] File validation (type against allowlist, size ≤ 50MB)
- [x] `GET /api/v1/documents` — list all documents (paginated, filterable by status/file_type)
- [x] `GET /api/v1/documents/{id}` — document detail + processing status stubs
- [x] `GET /api/v1/documents/{id}/status` — processing status breakdown
- [x] `DELETE /api/v1/documents/{id}` — remove file from disk + DB record (admin only)
- [x] File storage: local disk with UUID-named files in UPLOAD_DIR
- [x] Admin-only enforcement on upload/delete, auth required on list/get
- [x] 30/30 unit tests passing (16 documents + 12 auth + 2 health)

**Postman Tests:** Upload PDF/DOCX/TXT/XLSX/PPTX, reject invalid types, list/get/delete documents.

---

## Milestone 4: Document Processing & Text Extraction
**Status:** Complete
**Goal:** Uploaded docs are parsed, chunked, and stored with metadata.

- [x] PDF parser (PyPDF2)
- [x] DOCX parser (python-docx)
- [x] TXT parser (plain text)
- [x] XLSX/XLS parser (openpyxl)
- [x] PPTX parser (python-pptx)
- [x] Text chunking (recursive character splitter, 1024 tokens, 200 overlap)
- [x] Chunk model (id, document_id, content, chunk_index, page_number, chunk_metadata, embedding_status)
- [x] Background task: auto-process after upload (`run_processing_pipeline`)
- [x] `GET /api/v1/documents/{id}/status` — real processing progress (chunk counts)
- [x] `GET /api/v1/documents/{id}` — real chunk_count in detail response
- [x] Error handling for corrupted/unreadable files (status → "failed" + error_message)
- [x] Alembic migration: `a5da66bf1bc2_add_chunks_table.py` (initial schema: users + documents + chunks)
- [x] 44/44 unit tests passing (14 processing + 16 documents + 12 auth + 2 health)

**Postman Tests:** Upload triggers processing, chunks created, status updates correctly.

---

## Milestone 5: Embedding Generation & Vector Store
**Status:** Complete
**Goal:** Chunks are embedded and stored in vector DB for similarity search.

- [x] Vector store abstract base class (`VectorStore` ABC + `get_vector_store` factory)
- [x] Pinecone implementation (`PineconeStore` — upsert/search/delete/count/health_check)
- [x] Chroma implementation — local dev fallback (`ChromaStore` with persistent client)
- [x] OpenAI embedding service (`text-embedding-3-large` via `OpenAIProvider.embed()`)
- [x] LLM provider ABC (`LLMProvider` + `get_llm_provider` factory; complete/stream/entities stubbed)
- [x] Background task: `embed_document_chunks` called after text extraction in `process_document`
- [x] `GET /api/v1/documents/{id}/embeddings/status` — per-chunk embedding progress
- [x] Batch embedding (configurable `EMBEDDING_BATCH_SIZE`, default 100; per-batch error isolation)
- [x] Delete embeddings when document deleted (best-effort via `store.delete(document_id)`)
- [x] Health check updated to ping configured vector store
- [x] Graceful skip when `OPENAI_API_KEY` not set (chunks remain "pending")
- [x] 55/55 unit tests passing (11 embedding + 14 processing + 16 documents + 12 auth + 2 health)

**Postman Tests:** Document fully indexed, embedding status complete, vector count matches chunks.

---

## Milestone 6: Graph DB Integration (Entity & Relationship Extraction)
**Status:** Complete
**Goal:** Entities and relationships extracted from chunks, stored in Neo4j.

- [x] Graph store abstract base class (`GraphStore` ABC + `get_graph_store` factory)
- [x] Neo4j implementation (`Neo4jStore` — add_entity/relationship/traverse/search/get/delete/health_check)
- [x] Entity extraction via LLM (GPT-4o JSON mode with typed entity/relationship schema)
- [x] Relationship extraction via LLM (same call; types: RELATES_TO, AUTHORED_BY, CITES, REFERENCES, PRECEDES, CONFLICTS_WITH)
- [x] Background task: graph enrichment after embedding (Phase 3 in `process_document`)
- [x] `GET /api/v1/documents/{id}/entities` — list extracted entities
- [x] `GET /api/v1/documents/{id}/relationships` — list relationships
- [x] Graceful degradation if Graph DB unavailable (per-chunk timeout 10s, store init failure swallowed)
- [x] Delete graph data when document deleted (best-effort `delete_document_data`)
- [x] Health check updated to ping configured graph store
- [x] Graceful skip when `OPENAI_API_KEY` not set (graph extraction skipped)
- [x] 71/71 unit tests passing (16 graph + 11 embedding + 14 processing + 16 documents + 12 auth + 2 health)

**Postman Tests:** Entities/relationships extracted, queryable, deletion cascades.

---

## Milestone 7: RAG Query Engine
**Status:** Complete
**Goal:** User asks a question, system retrieves relevant context from vector + graph.

- [x] LLM provider ABC already in place (Milestone 5); `complete()` and `complete_stream()` implemented on `OpenAIProvider`
- [x] `complete()` — GPT-4o, temperature 0.1, max 1000 tokens; context injected as system message
- [x] `complete_stream()` — same but streams token deltas via async generator
- [x] Query processing pipeline in `QueryService.execute()`:
  1. Embed user query (`llm.embed`)
  2. Vector similarity search top 10 (`store.search`)
  3. Graph traversal for entity relationships from matched docs (best-effort)
  4. Merge + deduplicate by chunk_id; build context string (capped at 8k chars)
  5. LLM completion with system prompt + context
  6. Citation formatting — DB lookup for original_filename, page, excerpt
  7. Confidence scoring (High ≥3 unique docs, Medium = 2, Low ≤1)
- [x] `POST /api/v1/query` — authenticated, returns `QueryResponse`
- [x] `POST /api/v1/query/stream` — returns `StreamingResponse` SSE (token/citation/done events)
- [x] Graceful 400 when `OPENAI_API_KEY` not configured
- [x] Graph unavailability degrades gracefully (logs warning, continues with vector-only)
- [x] `ChromaStore.search()` normalised to return similarity (1 − distance) for consistent scoring
- [x] 93/93 unit tests passing (22 query + 16 graph + 11 embedding + 14 processing + 16 documents + 12 auth + 2 health)

**Postman Tests:** Query returns answer + citations, confidence scores correct, no hallucinated sources.

---

## Milestone 8: Conversational Context
**Status:** Pending
**Goal:** Users can ask follow-up questions within a conversation thread.

- [ ] Conversation model (id, user_id, created_at)
- [ ] Message model (id, conversation_id, role, content, citations, created_at)
- [ ] `POST /api/v1/conversations` — start new conversation
- [ ] `POST /api/v1/conversations/{id}/messages` — send follow-up
- [ ] `GET /api/v1/conversations` — list user's conversations
- [ ] `GET /api/v1/conversations/{id}` — full conversation history
- [ ] Context window management (include recent messages in prompt)
- [ ] Query history sidebar data

**Postman Tests:** Multi-turn conversation works, follow-ups use context, history retrievable.

---

## Milestone 9: Feedback System
**Status:** Pending
**Goal:** Users rate answers, feedback stored for KPI tracking.

- [ ] Feedback model (id, message_id, user_id, rating, comment, created_at)
- [ ] `POST /api/v1/feedback` — submit thumbs up/down + optional comment
- [ ] `GET /api/v1/feedback/stats` — accuracy rate, total ratings (admin)
- [ ] `GET /api/v1/feedback` — list all feedback (admin, paginated)
- [ ] Feedback linked to query/answer/conversation for traceability

**Postman Tests:** Submit feedback, retrieve stats, filter by date range.

---

## Milestone 10: Rate Limiting & Admin Controls
**Status:** Pending
**Goal:** Query rate limits enforced, admin can configure and monitor usage.

- [ ] Rate limiter middleware (configurable queries/user/hour, default: 20)
- [ ] `GET /api/v1/admin/usage` — current usage per user
- [ ] `PUT /api/v1/admin/rate-limits` — configure rate limits
- [ ] `GET /api/v1/admin/system-health` — system status (DB, vector store, graph, LLM)
- [ ] Graceful messaging when limit reached (includes reset time)
- [ ] Progressive warnings at 80% usage

**Postman Tests:** Rate limit hit returns 429, admin can adjust limits, usage stats accurate.

---

## Milestone 11: Integration Testing & Golden Dataset Evaluation
**Status:** Pending
**Goal:** End-to-end pipeline validated, golden dataset passes ≥90% accuracy.

- [ ] Create golden dataset (20 queries with ground-truth answers)
- [ ] End-to-end test: upload → index → query → verify answer
- [ ] Citation accuracy validation (zero hallucinated sources)
- [ ] Latency benchmarks (P50 < 3s, P95 < 7s)
- [ ] Graph DB vs vector-only comparison test
- [ ] Error handling tests (corrupted files, API failures, rate limits)

**Pass Criteria:** 18/20 correct answers, zero hallucinated citations, P95 < 7s.

---

## Notes
- Each milestone should be completed and tested before starting the next
- Use Postman collection to validate all endpoints
- Keep `.env.example` updated with any new config values
- Update `MILESTONES.md` status as work progresses
