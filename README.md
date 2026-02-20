# Enterprise AI Memory Tool

A modular, privacy-first document intelligence platform that enables knowledge workers to find accurate answers from thousands of internal documents in seconds.

## Architecture

- **Backend:** Python FastAPI with clean architecture (services, repositories, infrastructure)
- **Shared:** TypeScript type definitions shared between frontend and backend API contracts
- **Frontend:** (Coming later) Next.js App Router + React + Tailwind CSS

## Key Features

- Document upload & indexing (PDF, DOCX, TXT)
- Dual retrieval: Vector similarity (Pinecone) + Graph relationships (Neo4j)
- RAG-powered answers with source citations and confidence scores
- Conversational follow-up questions
- Pluggable architecture: swap LLM providers, vector stores, and graph DBs via config

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+ (for shared types)
- Neo4j (local or Aura)
- Pinecone account (or Chroma for local dev)
- OpenAI API key

### Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Edit with your API keys
uvicorn app.main:app --reload --port 8000
```

### Development

See [MILESTONES.md](./MILESTONES.md) for the feature roadmap and current progress.
