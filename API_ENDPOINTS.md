# Backend API Endpoints

Base URL: `http://localhost:8000`

---

## System

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/` | — | Root / API info |
| `GET` | `/api/v1/health` | — | Health check (DB, vector store, graph DB) |

---

## Authentication — `/api/v1/auth`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/auth/register` | — | Register a new user |
| `POST` | `/api/v1/auth/login` | — | Login, returns JWT token |
| `GET` | `/api/v1/auth/me` | JWT | Get current user profile |

---

## Documents — `/api/v1/documents`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/documents/upload` | JWT + Admin | Upload one or more files (triggers background processing) |
| `GET` | `/api/v1/documents` | JWT | List documents (paginated; filters: `status`, `file_type`) |
| `GET` | `/api/v1/documents/{id}` | JWT | Get document detail + processing status |
| `GET` | `/api/v1/documents/{id}/status` | JWT | Processing status breakdown |
| `GET` | `/api/v1/documents/{id}/embeddings/status` | JWT | Per-chunk embedding progress |
| `GET` | `/api/v1/documents/{id}/entities` | JWT | Extracted entities (requires Neo4j) |
| `GET` | `/api/v1/documents/{id}/relationships` | JWT | Entity relationships (requires Neo4j) |
| `DELETE` | `/api/v1/documents/{id}` | JWT + Admin | Delete document + all associated data |

---

## Query — `/api/v1/query`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/query` | JWT | RAG query → answer + citations + confidence score |
| `POST` | `/api/v1/query/stream` | JWT | Same pipeline, streamed as Server-Sent Events (SSE) |

### SSE Event Types (`/api/v1/query/stream`)
```json
{ "type": "token",    "data": "<partial answer text>" }
{ "type": "citation", "data": "<JSON-serialised Citation>" }
{ "type": "done",     "data": "" }
{ "type": "error",    "data": "<error message>" }
```

---

## Planned (not yet implemented)

| Endpoint Group | Milestone | Status | Planned Routes |
|---------------|-----------|--------|----------------|
| `/api/v1/conversations` | Milestone 8 | TODO | — |
| `/api/v1/feedback` | Milestone 9 | TODO | `POST /`, `GET /`, `GET /stats` |
| `/api/v1/admin` | Milestone 10 | TODO | `GET /usage`, `PUT /rate-limits`, `GET /system-health`, `GET /documents/stats` |

### Feedback (`/api/v1/feedback`) — planned spec
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/feedback` | JWT | Submit thumbs up/down rating with optional comment |
| `GET` | `/api/v1/feedback` | JWT + Admin | List all feedback (paginated, with query context) |
| `GET` | `/api/v1/feedback/stats` | JWT + Admin | Aggregated stats: total, thumbs up/down, accuracy rate, daily breakdown |

### Admin (`/api/v1/admin`) — planned spec
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/v1/admin/usage` | JWT + Admin | Per-user query usage stats for current period |
| `PUT` | `/api/v1/admin/rate-limits` | JWT + Admin | Update global rate limit configuration |
| `GET` | `/api/v1/admin/system-health` | JWT + Admin | Full system health with component latencies |
| `GET` | `/api/v1/admin/documents/stats` | JWT + Admin | Document counts by status, total size, chunk count |
