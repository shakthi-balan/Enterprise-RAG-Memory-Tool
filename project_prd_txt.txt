# CONTENTS

- Abstract
- Business Objectives
- KPI
- Success Criteria
- User Journeys
- Scenarios
- User Flow
- Functional Requirements
- Architecture Recommendations
- Model Requirements
- Data Requirements
- Prompt Requirements
- Testing & Measurement
- Risks & Mitigations
- Costs
- Assumptions & Dependencies
- Compliance/Privacy/Legal
- GTM/Rollout Plan

## 📝 Abstract

Enterprise AI Memory Tool is a modular, privacy-first document intelligence platform that enables knowledge workers, IT professionals, lawyers, insurance analysts, and healthcare providers to find accurate answers from thousands of internal documents in seconds. Unlike monolithic AI solutions, the system uses a pluggable architecture (UI, reasoning engine, RAG system, Graph DB) that allows enterprises to maintain complete data control, swap components independently, and deploy on-premises or in private cloud environments. The Graph DB foundation provides relationship-based retrieval as a key differentiator, surfacing connections between documents that pure vector search cannot discover.

## 🎯 Business Objectives

- Enable enterprises to leverage AI for institutional knowledge without compromising data privacy or vendor lock-in
- Reduce time spent on manual document research from hours to seconds, improving decision quality across legal, insurance, medical, and knowledge work domains
- Provide a flexible, future-proof architecture that allows customers to adopt new AI models and technologies as they emerge
- Establish Graph DB-powered relationship discovery as a market differentiator against vector-only RAG solutions
- Build trust through demonstrable accuracy, source citations, and transparent data handling

## 📊 KPI

| GOAL | METRIC | QUESTION |
|------|--------|----------|
| Answer Quality | Query Accuracy Rate | What % of answers are rated helpful (thumbs up) by users? Target: >85% in weeks 8-12 |
| Efficiency Gain | Time Saved Per Query | How much faster is this vs manual document search? Target: 10x reduction (e.g., 30min → 3min) |
| System Coverage | Document Coverage % | What % of company documents are successfully indexed? Target: >90% of uploaded docs |

## 🏆 Success Criteria

- **Demo Success (Week 1):** Working prototype demonstrates upload → index → query → accurate answer with citations for 3 potential enterprise clients within 3 days
- **Pilot Success (Weeks 4-8):** First paying customer completes 30-day pilot with >80% query accuracy and measurable time savings
- **Launch Success (Weeks 8-12):** 3-5 enterprise customers in production, sustained >85% accuracy rate, positive case studies from legal or insurance verticals
- **Technical Validation:** Graph DB relationship discovery provides demonstrably better results than vector-only baseline in comparative testing

## 🚶‍♀️ User Journeys

**Journey 1: Legal Research (Lawyer)**
Sarah, a corporate lawyer, needs to find precedents related to a specific contract clause across 5,000 past agreements. She types her question into the AI Memory Tool, which surfaces 8 relevant contract excerpts with citations in under 5 seconds. The Graph DB reveals that three of these contracts reference a key regulatory change, a connection she wouldn't have found manually. She saves 2 hours of research time and delivers a more informed opinion to her client.

**Journey 2: Claims Investigation (Insurance Analyst)**
Marcus is reviewing a complex insurance claim. He queries the system for similar claims from the past 3 years. The tool returns 12 related cases with outcomes, adjuster notes, and policy interpretations. The Graph DB highlights that 4 of these cases involved the same medical facility, suggesting a pattern. Marcus completes his investigation in 15 minutes instead of the usual 2 hours, with higher confidence in his decision.

**Journey 3: IT Administration (IT Manager)**
Elena needs to onboard the system for her 200-person organization. She uploads 10,000 company documents (policies, procedures, project docs) via the admin interface. The system indexes them overnight with 95% coverage. She configures rate limiting to control costs and sets up user access. The modular architecture gives her confidence that when the company wants to switch to a local LLM in 6 months, it's a configuration change, not a rebuild.

## 📖 Scenarios

1. **New employee onboarding:** HR staff query the system for handbook policies, benefits info, and procedural guides to answer new hire questions instantly
2. **Medical record review:** Doctors search patient history, lab results, and treatment protocols across thousands of records to inform diagnosis
3. **Compliance audit:** Legal teams verify policy adherence by querying contracts, communications, and compliance documents across time periods
4. **Knowledge transfer:** Senior employees' expertise (captured in reports, emails, memos) becomes searchable for junior staff
5. **Cross-department research:** Product teams find engineering specs, customer feedback, and design docs across siloed repositories

## 🕹️ User Flow

**Happy Path (V1 Demo Scope):**
1. IT Admin logs 

2. Admin uploads batch of documents (PDF, DOCX, TXT) via drag-and-drop or folder selection
3. System validates files, begins indexing (vector embeddings + Graph DB entity/relationship extraction)
4. Progress indicator shows indexing status; admin receives completion notification
5. End user logs into search interface
6. User types natural language question in search bar
7. System processes query through reasoning engine, searches vector store and Graph DB
8. Results display with: direct answer summary, source document citations (clickable), relevant excerpts, confidence score
9. User clicks thumbs up/down to rate answer quality (feedback stored for metrics)
10. User can refine query or ask follow-up questions in conversational thread

**Alternative Flows:**
- Document indexing fails (unsupported format, corrupted file) → User sees error message with specific file name and retry option
- Query returns no results → System suggests query refinements or shows closest partial matches
- Rate limit reached → User sees friendly message with wait time or option to upgrade quota

## 🧰 Functional Requirements

### Core Features (V1 - 3 Day Demo)

**Document Upload & Indexing**
- As an IT admin, I can upload multiple documents (PDF, DOCX, TXT up to 50MB each) so that users can query them
  - Accept drag-and-drop and file browser selection
  - Show real-time upload progress
  - Validate file types and sizes before processing
  - Display indexing queue with status per document
  - Send completion notification when batch finishes

**Query Interface**
- As a user, I can type natural language questions so that I get answers from our documents
  - Single search bar with placeholder examples
  - Support multi-sentence questions and follow-ups
  - Display "thinking" indicator during processing (target <5 sec response)
  - Show query history in sidebar for easy reference

**Answer Display**
- As a user, I see accurate answers with source citations so that I can verify and trust the results
  - Answer summary at top (2-3 sentences)
  - Expandable source citations with document name, page/section, excerpt
  - Confidence score indicator (High/Medium/Low)
  - "View full document" links for each source
  - Copy answer button for easy sharing

**Feedback Collection**
- As a user, I can rate answers with thumbs up/down so that the system tracks accuracy
  - Visible thumbs up/down buttons below each answer
  - Optional text field for additional feedback
  - Confirmation message when feedback submitted
  - Feedback stored with query/answer/timestamp for KPI tracking

**Rate Limiting**
- As an admin, the system enforces rate limits so that API costs stay controlled
  - Configurable queries per user per hour (default: 20)
  - Graceful degradation message when limit reached
  - Admin dashboard shows current usage vs limits

### Auth & Access (V1 Minimal)

| SECTION | SUB-SECTION | USER STORY & EXPECTED BEHAVIORS | SCREENS |
|---------|-------------|----------------------------------|---------|
| Admin Login | Email/Password | Admin logs in with credentials. Simple form with email and password fields. Success redirects to admin dashboard. | TBD |
| User Login | Email/Password | End user logs in with credentials. Simple form. Success redirects to search interface. | TBD |
| Session | Token-based | JWT tokens with 24hr expiry. Auto-logout on expiry with redirect to login. | N/A |

*Note: Multi-user permissions, SSO, role-based access deferred to V2*

### Deferred to V2
- Multi-user permission levels (read-only, contributor, admin)
- Additional file types (Excel, PowerPoint, images with OCR)
- Admin analytics dashboard (query trends, accuracy over time, usage by department)
- Automated feedback loops (retraining based on thumbs down patterns)
- Advanced Graph DB visualizations showing document relationships
- Multi-tenant isolation for SaaS deployment

## 🏗️ Architecture Recommendations

### Recommended Architecture (Modular, 3-Day Demo Focus)

```
┌─────────────────────────────────────────────────────────────┐
│                         FRONTEND                             │
│  Next.js App Router + React + Tailwind CSS                  │
│  - /admin (upload, monitoring)                               │
│  - /search (query interface)                                 │
│  - /api/proxy (rate limiting layer)                          │
└──────────────────┬──────────────────────────────────────────┘
                   │ REST/HTTP
┌──────────────────▼──────────────────────────────────────────┐
│                    PYTHON BACKEND                            │
│  FastAPI Service (async endpoints)                           │
│  - /upload → file processing → indexing pipeline             │
│  - /query → retrieval → reasoning → response                 │
│  - /feedback → store ratings                                 │
└─────┬────────────────────┬──────────────────┬───────────────┘
      │                    │                  │
      │ LlamaIndex         │ OpenAI API       │ Pinecone API
      │ Orchestration      │ (embeddings +    │ (vector store)
      │                    │  completion)      │
      ▼                    ▼                  ▼
┌─────────────┐   ┌──────────────┐   ┌──────────────┐
│  Graph DB   │   │  LLM Layer   │   │ Vector Store │
│  (Neo4j or  │   │  (OpenAI     │   │  (Pinecone)  │
│   Neptune)  │   │   gpt-4o)    │   │              │
│             │   │              │   │              │
│  Entities + │   │ Switchable:  │   │ Switchable:  │
│ Relationships│   │ - Claude     │   │ - Chroma     │
│             │   │ - Local Llama│   │ - Weaviate   │
│  Future:    │   │ - Mistral    │   │ - pgvector   │
│  Local Neo4j│   │              │   │              │
└─────────────┘   └──────────────┘   └──────────────┘
```

### Component Responsibilities

**Next.js Frontend**
- User authentication and session management
- File upload UI with progress tracking
- Query interface with conversational UX
- Rate limiting enforcement (client + server side)
- Environment variable management for API keys

**Python Backend (FastAPI)**
- Document ingestion: parse PDFs/DOCX, chunk text (512-1024 tokens with overlap)
- Dual indexing pipeline:
  - Vector embeddings via OpenAI `text-embedding-3-large` → Pinecone
  - Entity/relationship extraction via GPT-4o → Graph DB
- Query processing:
  1. Convert natural language query to embeddings
  2. Parallel retrieval: vector similarity search (top 10) + Graph DB traversal (related entities)
  3. Rerank combined results by relevance
  4. Generate answer via LLM with retrieved context + citations
- Feedback storage in lightweight SQLite DB (demo) → PostgreSQL (production)

**LlamaIndex Role**
- Abstracts vector store and LLM connections for easy swapping
- Handles chunking strategies and metadata management
- Built-in citation tracking for source attribution
- Query engine with configurable retrieval modes (vector, graph, hybrid)

**Graph DB (Neo4j recommended for demo)**
- Nodes: Documents, Entities (people, places, concepts, dates)
- Relationships: REFERENCES, RELATES_TO, AUTHORED_BY, CITES
- Cypher queries to find document clusters and hidden connections
- Advantage over vector-only: "Show me all contracts that reference the same regulation" surfaces implicit links

### Pluggability Strategy

Each component exposes a standard interface:

```python
# Backend abstractions for swappability
class VectorStore(ABC):
    def index(docs): pass
    def search(query, top_k): pass

class LLMProvider(ABC):
    def embed(text): pass
    def complete(prompt, context): pass

class GraphStore(ABC):
    def add_entity(entity, metadata): pass
    def add_relationship(source, target, type): pass
    def traverse(start_node, depth): pass
```

Config file determines which implementations to use:
```yaml
vector_store: pinecone  # or chroma, weaviate, pgvector
llm_provider: openai    # or anthropic, ollama, together
graph_store: neo4j      # or neptune, memgraph
```

## 🔧 Model Requirements

| SPECIFICATION | REQUIREMENT | RATIONALE |
|---------------|-------------|-----------|
| Open vs Proprietary | Proprietary for demo (OpenAI), open-source provisions in code | OpenAI provides best accuracy/speed for 3-day demo. Code structured to swap in Llama 3, Mistral, or other local models post-demo for on-prem deployments. |
| Context Window | 128k tokens minimum | Enterprise documents are long (50+ page contracts, medical histories). Need large context to fit multiple retrieved chunks plus conversation history. GPT-4o (128k) meets this. |
| Modalities | Text primary, vision optional for V2 | V1 focuses on text extraction from PDFs/DOCX. V2 can add vision models for charts, diagrams, handwritten notes via GPT-4o-vision. |
| Fine Tuning Capability | Not required for V1 | RAG with prompt engineering sufficient for demo. Fine-tuning considered in V2 if domain-specific terminology (legal, medical) needs reinforcement. |
| Latency | P50 < 3 sec, P95 < 7 sec | Enterprise users expect near-instant search. Parallel retrieval (vector + graph) and streaming responses keep perceived latency low. GPT-4o provides fast inference. |
| Parameters | 1B+ for local models (future) | When switching to local LLMs, need sufficient parameter count for reasoning quality. Llama 3 8B or Mistral 7B minimum for comparable accuracy. |
| Embeddings | OpenAI `text-embedding-3-large` (3072 dim) | High-quality embeddings critical for retrieval accuracy. This model balances performance and cost. Future: local sentence-transformers for on-prem. |

### Model Switching Provisions

**Current (Demo):**
- Embeddings: OpenAI `text-embedding-3-large`
- Completion: OpenAI `gpt-4o`

**Supported in Code (Post-Demo):**
- **Anthropic Claude**: Drop-in replacement via LlamaIndex, better for long-form analysis
- **Local Ollama**: Run Llama 3.1 or Mistral locally for full on-prem deployment
- **Together.ai**: Cost-effective inference for scaled production
- **Local Embeddings**: sentence-transformers/all-MiniLM-L6-v2 for airgapped environments

Configuration managed via environment variables and LlamaIndex service context:
```python
# Easy model swapping example
from llama_index import ServiceContext, OpenAI, Ollama

if config.llm_provider == "openai":
    llm = OpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_KEY"))
elif config.llm_provider == "ollama":
    llm = Ollama(model="llama3.1:8b", base_url="http://localhost:11434")

service_context = ServiceContext.from_defaults(llm=llm, embed_model=...)
```

## 🧮 Data Requirements

### Indexing Pipeline

**Document Processing:**
1. Parse uploaded files (PyPDF2 for PDF, python-docx for DOCX, plain text for TXT)
2. Extract text with metadata preservation (filename, upload date, page numbers)
3. Chunk text using recursive character splitter (chunk size: 1024 tokens, overlap: 200 tokens) to maintain context across boundaries
4. Generate embeddings for each chunk via OpenAI API
5. Extract entities and relationships via GPT-4o with structured prompt:
   - Entities: proper nouns, dates, monetary values, key concepts
   - Relationships: co-mentions, citations, temporal sequences
6. Store chunks + embeddings in Pinecone with metadata
7. Store entities + relationships in Graph DB with document references

**Data Volume (Demo):**
- Target: 100-500 documents (50MB - 2GB total) representing realistic enterprise corpus
- Indexing time budget: <30 minutes for demo dataset
- Example: 200 legal contracts (avg 20 pages each) = ~4,000 pages = ~2M tokens

**Data Quality:**
- Text extraction accuracy >95% (validate on sample docs)
- Entity extraction recall >80% for key entity types (names, dates, amounts)
- Graph DB should surface at least 3-5 meaningful relationship clusters per 100 docs

### Fine-Tuning Plan (V2)

Not required for V1. If accuracy <85% after RAG optimization, consider:
- Collect 500+ query/answer pairs with human ratings
- Fine-tune GPT-4o on domain-specific patterns (legal terminology, medical abbreviations)
- Iterative fine-tuning with feedback loop integration

### Data Privacy & Retention

- **No data leaves customer environment in production:** On-prem deployment keeps all docs, embeddings, and queries local
- **Demo environment:** Use synthetic or publicly available documents (case law, anonymized insurance examples)
- **Retention:** Documents and embeddings stored indefinitely unless admin deletes. Query logs retained 90 days for analytics, then purged.
- **PII Handling:** System does not automatically detect/redact PII in V1. Enterprises responsible for uploading appropriate documents. V2 can add PII detection via Presidio or similar.

## 💬 Prompt Requirements

### System Prompts

**Query Answering Prompt Template:**
```
You are an expert research assistant for [Company Name]. Your job is to provide accurate, concise answers based ONLY on the provided document context. 

RULES:
1. Answer using only information from the context below. If the answer isn't in the context, say "I don't have enough information to answer that."
2. Always cite sources using [Document Name, Page X] format.
3. If multiple sources conflict, acknowledge the discrepancy.
4. Keep answers under 200 words unless the query explicitly requests detail.
5. Use professional, neutral tone appropriate for business/legal/medical settings.

CONTEXT:
{retrieved_chunks}

QUESTION:
{user_query}

ANSWER:
```

**Entity Extraction Prompt (for Graph DB):**
```
Extract all entities and relationships from the following document excerpt. Return JSON only.

ENTITIES: people, organizations, locations, dates, monetary amounts, legal concepts, medical terms
RELATIONSHIPS: cites, references, authored_by, relates_to, precedes, conflicts_with

Document: {chunk_text}

Output format:
{
  "entities": [{"text": "...", "type": "...", "span": [start, end]}],
  "relationships": [{"source": "...", "target": "...", "type": "..."}]
}
```

### Personalization

- **Tone:** Professional, concise, jargon-appropriate for vertical (legal: formal, medical: clinical)
- **Output Format:** Structured answer + bulleted citations by default. JSON output option for API users in V2.
- **Confidence Scores:** High (>3 relevant sources), Medium (2 sources), Low (1 source or weak match)

### Refusal Handling

- **Out of scope questions:** "I can only search your uploaded documents. This question seems outside that scope."
- **Insufficient context:** "I found [N] potentially relevant documents, but none contain enough detail to answer confidently. Here's what I found: [snippets]"
- **No results:** "No documents match your query. Try rephrasing or checking if relevant documents are uploaded."

### Accuracy Targets

- **Citation accuracy:** 100% of cited sources must contain stated information (zero hallucinated citations)
- **Answer relevance:** >85% of answers rated helpful by users (thumbs up KPI)
- **Retrieval precision:** Top 3 retrieved chunks should contain answer 80%+ of the time

## 🧪 Testing & Measurement

### Offline Evaluation (Pre-Demo)

**Golden Dataset:**
- Create 20 test queries with ground-truth answers from sample documents
- Questions span: factual lookup, multi-document synthesis, temporal reasoning, entity relationships
- Example: "What was the settlement amount in the Johnson v. Acme case?" → Verify answer + citation correctness

**Pass Criteria:**
- 18/20 queries (90%) return correct answer with valid citation
- Zero hallucinated sources
- Average retrieval latency <3 seconds
- Graph DB contributes unique information in at least 5/20 queries (vs vector-only)

**Rubric:**
- Correct Answer + Valid Citation = 5 points
- Partially Correct Answer + Valid Citation = 3 points
- Correct Citation but Wrong Answer = 1 point
- Hallucinated Source = 0 points (critical failure)

### Online Measurement (Post-Launch)

**A/B Testing Plan (V2):**
- Control: Vector-only retrieval
- Treatment: Hybrid vector + Graph DB retrieval
- Metric: Query accuracy rate (thumbs up %)
- Hypothesis: Graph DB improves accuracy by 10+ percentage points

**Guardrails:**
- **Latency alarm:** Alert if P95 latency exceeds 10 seconds for 5 consecutive minutes
- **Accuracy alarm:** Alert if thumbs up rate drops below 70% over 50 queries
- **Cost alarm:** Alert if daily API spend exceeds $100 (demo budget)

**Rollback Trigger:**
- Accuracy rate <60% after 100 queries → revert to previous prompt/retrieval logic
- System errors >5% of queries → investigate and potentially disable faulty component (e.g., Graph DB if causing timeouts)

### Live Performance Tracking

**Dashboard Metrics:**
1. **Query Volume:** Total queries per day, per user
2. **Accuracy Rate:** % thumbs up (daily, 7-day rolling average)
3. **Latency Distribution:** P50, P95, P99 response times
4. **Retrieval Stats:** Avg chunks retrieved per query, Graph DB hit rate
5. **Cost Tracking:** API calls and token usage per day
6. **Error Rate:** Failed queries, timeouts, indexing failures

**Alerting:**
- Slack/email alerts for guardrail breaches
- Weekly summary report with KPI trends for stakeholders

## ⚠️ Risks & Mitigations

| RISK | MITIGATION |
|------|-----------|
| **Inaccurate answers damage enterprise trust (Critical)** | 1. Enforce citation-only rule in prompts (no speculation). 2. Run offline eval on golden dataset before every demo. 3. Show confidence scores so users know when to verify. 4. Collect feedback to identify accuracy gaps and retrain prompts. 5. Offer "verify sources" button linking to original docs. |
| **Query latency too slow (>5 sec) frustrates users** | 1. Parallel retrieval: vector and graph queries run simultaneously. 2. Use streaming responses to show partial answers immediately. 3. Optimize chunk size and retrieval top-k (start with 10, tune down if slow). 4. Cache frequent queries with Redis (V2). 5. Set P95 latency alert at 7 seconds to catch regressions. |
| **Privacy leak or data exposure via API logs** | 1. Use API providers with SOC 2 compliance and DPA agreements (OpenAI Business, Pinecone Enterprise). 2. Configure zero-retention policies for API requests. 3. For sensitive pilots, deploy on-prem from day 1 (costs time but mandatory for healthcare/legal). 4. Never log full query/answer text in application logs, only metadata. 5. Encrypt data at rest (Graph DB, vector store) and in transit (TLS 1.3). |
| **Graph DB indexing fails or is too slow** | 1. Gracefully degrade to vector-only retrieval if Graph DB unavailable. 2. Async indexing: vector embeddings complete first, graph enrichment happens in background. 3. Set timeout on entity extraction (10 sec per chunk), skip on failure. 4. Monitor graph query performance, add indexes on frequent traversal patterns. |
| **Rate limiting breaks user experience** | 1. Clear, friendly messaging when limit hit: "You've used 20 queries this hour. Next reset at 3:15 PM." 2. Admin configurable limits per user role. 3. Progressive limits: warn at 80%, soft block at 100%. 4. V2: purchase additional quota option. |
| **Document upload failures (format issues, size limits)** | 1. Pre-upload validation: file type, size, basic integrity check. 2. Show specific error messages: "Contract_Q4.pdf failed - file may be corrupted. Please re-upload." 3. Batch upload allows partial success (7/10 docs indexed, 3 failed with details). 4. Support most common formats first (PDF, DOCX, TXT), expand in V2. |
| **Model API outages break the system** | 1. Implement retry logic with exponential backoff (3 retries over 10 sec). 2. Fallback to cached responses for identical recent queries (V2). 3. Status page showing system health, including API provider status. 4. Multi-model support lets customers switch providers if one is down. |
| **Costs spiral during demo or pilot** | 1. Hard rate limits: 100 queries/day during demo, 500/day during pilot. 2. Track token usage per query and alert if anomalies (e.g., runaway context). 3. Use cheaper embeddings for non-critical use cases (V2: local embeddings). 4. Budget dashboard for admins showing spend vs. limit. |

## 💰 Costs

### Development Costs (3-Day Demo)

| ITEM | ESTIMATE | NOTES |
|------|----------|-------|
| Engineer time | 3 days × 1-2 engineers | Assume 1 full-stack engineer can build V1 with provided architecture. 2 engineers safer for 3-day deadline. |
| OpenAI API (development/testing) | $50-100 | Embedding 500 docs (~2M tokens) ≈ $1. Testing queries (~100k tokens) ≈ $10. Buffer for errors/iteration. |
| Pinecone (Starter tier) | $70/month | 1 index, sufficient for demo. Includes 100k vectors, enough for chunked 500 docs. |
| Neo4j Aura (free tier) | $0 | Free tier supports up to 50k nodes, adequate for demo. Upgrade to $65/mo for production. |
| Hosting (Vercel/Railway) | $20-50/month | Next.js on Vercel free tier + Python backend on Railway hobby ($5-20). |
| Sample documents | $0 | Use publicly available legal cases, anonymized datasets, or synthetic data. |
| **Total (Demo)** | **~$200** | One-time + first month subscriptions. |

### Operational Costs (Per Customer, Monthly)

| ITEM | ESTIMATE (LOW) | ESTIMATE (HIGH) | ASSUMPTIONS |
|------|----------------|-----------------|-------------|
| Embeddings (OpenAI) | $10 | $100 | Low: 1k docs, refresh quarterly. High: 10k docs, monthly refresh. |
| Completions (OpenAI) | $50 | $500 | Low: 1k queries/month @ $0.05 avg. High: 10k queries @ $0.05 avg (2k input + 500 output tokens). |
| Pinecone | $70 | $250 | Starter ($70) to Standard ($250) based on vector count and query volume. |
| Neo4j Aura | $65 | $400 | Professional tier for production graph workloads. |
| Hosting | $50 | $200 | Backend compute scales with query volume. |
| **Total (Monthly)** | **~$250** | **~$1,500** | Per enterprise customer. Decreases with local models. |

### Cost Optimization Path (V2)

- **Local embeddings:** sentence-transformers eliminates OpenAI embedding costs (~$10-100/mo saved)
- **Local LLMs:** Llama 3 on customer hardware eliminates completion costs (~$50-500/mo saved), but shifts to capex (GPU servers)
- **Self-hosted vector store:** pgvector or Chroma eliminates Pinecone costs (~$70-250/mo saved)
- **Self-hosted Graph DB:** Neo4j Community Edition on-prem eliminates Aura costs (~$65-400/mo saved)

**Target for on-prem deployment:** <$100/month in hosting, zero per-query costs.

## 🔗 Assumptions & Dependencies

### Assumptions

1. **V1 collects thumbs up/down feedback but does not use it for automated retraining.** Feedback stored for KPI tracking; V2 implements feedback loops for prompt improvement.
2. **Demo uses hosted APIs (OpenAI, Pinecone, Neo4j Aura).** Production allows full on-prem deployment with local models and databases.
3. **Graph DB provides unique value over vector-only search.** Comparative testing during demo will validate this assumption. If Graph DB doesn't improve accuracy, fallback to vector-only architecture.
4. **LlamaIndex is optimal for this use case.** Chosen for RAG/citation strengths, but can pivot to LangChain if integration issues arise.
5. **3-day demo deadline is feasible with provided architecture.** Assumes 1-2 experienced engineers, no major blockers (API access, data availability). Risks: learning curve on Graph DB integration, unexpected format parsing issues.
6. **Enterprises will accept 80%+ accuracy for pilot.** Perfectionism is the enemy of launch; plan to iterate based on pilot feedback.
7. **Sample documents for demo are available or can be quickly sourced.** Public legal cases (CourtListener), anonymized insurance claims, or synthetic data can stand in for real customer docs.
8. **Rate limiting at 20 queries/user/hour is acceptable for demo.** Can be tuned based on user feedback during pilots.

### Dependencies

1. **OpenAI API access** with sufficient quota for embeddings and completions (Business tier preferred for zero-retention)
2. **Pinecone account** with Starter tier or higher
3. **Neo4j Aura account** (free tier adequate for demo, Professional for production)
4. **Next.js 14+ and Python 3.10+ development environment** with FastAPI, LlamaIndex, PyPDF2, python-docx libraries
5. **Demo dataset** of 100-500 representative enterprise documents
6. **Availability of 1-2 engineers** for 3-day sprint, plus product/design support for UI decisions
7. **Client environment for on-prem deployment** (V2): Kubernetes cluster or VM infrastructure, GPU servers for local LLM inference
8. **Compliance review** (legal/security team) before customer pilots, especially for healthcare (HIPAA) and legal (attorney-client privilege) verticals

## 🔒 Compliance/Privacy/Legal

### Regulatory Considerations

**GDPR (European customers):**
- Right to deletion: Admins can delete documents and associated embeddings/graph nodes
- Right to access: Users can export their query history and feedback
- Data processing agreements (DPAs) required with OpenAI, Pinecone, Neo4j

**HIPAA (Healthcare customers):**
- Business Associate Agreements (BAAs) required with all subprocessors
- OpenAI, Pinecone, Neo4j offer HIPAA-compliant tiers
- V1 demo should NOT use real patient data; use de-identified or synthetic medical records
- Production deployment must use on-prem to avoid PHI transmission to third parties

**SOC 2 Type II (Enterprise sales requirement):**
- Use SOC 2 compliant infrastructure providers (Vercel, Railway, or AWS/GCP)
- Implement audit logging for all data access and changes
- Annual penetration testing and security audits (V2)

**Attorney-Client Privilege (Legal customers):**
- Ensure no document content is logged or transmitted to third-party APIs beyond necessary processing
- Offer air-gapped on-prem deployment for highly sensitive legal work
- Clear terms that Anthropic/OpenAI do not train on customer data (zero-retention APIs)

### Data Governance

**Access Controls:**
- V1: Simple admin vs. user roles
- V2: Role-based access control (RBAC) with document-level permissions, SSO integration (Okta, Azure AD)

**Data Retention:**
- Documents: Stored until admin explicitly deletes
- Embeddings/Graph data: Deleted when source document deleted
- Query logs: 90-day retention for analytics, then auto-purged
- Feedback data: Retained indefinitely for model improvement unless user requests deletion

**Encryption:**
- At rest: AES-256 for databases (Pinecone, Neo4j support this)
- In transit: TLS 1.3 for all API calls and frontend-backend communication
- API keys: Stored in environment variables, never hardcoded

**Data Residency:**
- V1 (Demo): US-based API regions (Pinecone us-west, OpenAI US)
- V2: Support EU regions (Pinecone eu-west, OpenAI EU) for GDPR compliance
- On-prem: Customer controls all data residency

## 📣 GTM/Rollout Plan

### Milestones

**Week 1: Demo Sprint (Days 1-3)**
- Day 1: Setup infrastructure (Next.js, FastAPI, Pinecone, Neo4j, OpenAI)
- Day 2: Implement upload, indexing, and basic query flow
- Day 3: Polish UI, add citations and feedback, test with sample docs
- Deliverable: Working demo for 3 prospect meetings

**Week 2-3: Pilot Preparation**
- Refine based on demo feedback
- Add admin monitoring, improve error handling
- Prepare onboarding docs and training materials
- Security review and compliance checklist
- Deliverable: Pilot-ready system

**Week 4-8: Closed Pilot**
- Onboard 1-2 friendly enterprise customers (legal or insurance)
- Weekly check-ins to collect feedback
- Track KPIs: accuracy rate, time saved, document coverage
- Iterate on prompts, retrieval tuning, UI improvements
- Deliverable: Case study with measurable ROI

**Week 8-12: Limited Launch**
- Onboard 3-5 additional enterprise customers
- Publish case study and product landing page
- Refine pricing model based on usage patterns
- Begin V2 planning (multi-user permissions, local model support)
- Deliverable: Sustainable product with proven value

### Launch Strategy

**Target Segments (Priority Order):**
1. **Legal firms** (50-200 attorneys): High document volume, clear ROI on research time savings
2. **Insurance companies** (legacy/regional): Pattern recognition across claims is strong Graph DB use case
3. **Healthcare systems** (regional hospitals): Medical record search, but requires HIPAA compliance from day 1
4. **Enterprise IT teams** (Fortune 500): Internal knowledge management, but longer sales cycles

**Positioning:**
- **Primary:** "The only enterprise AI search with Graph DB intelligence—find connections pure vector search misses"
- **Secondary:** "Privacy-first, modular architecture that doesn't lock you into one AI vendor"
- **Proof Points:** 10x time savings, 85%+ accuracy, zero data exposure

**Channels:**
- Direct outreach to legal/insurance contacts (warm intros)
- LinkedIn thought leadership on RAG + Graph DB (technical audience)
- Product Hunt launch (V2 after polish)
- Industry conferences: Legaltech, InsureTech (V2)

### Phased Rollout

**Phase 1: Closed Beta (Week 4-8)**
- 1-2 pilot customers, white-glove onboarding
- Unlimited support, weekly sync calls
- Pricing: Free or deeply discounted in exchange for feedback and case study rights

**Phase 2: Limited Launch (Week 8-12)**
- 3-5 customers, standard onboarding process
- Email/Slack support with 24hr SLA
- Pricing: $500-2,000/month per customer based on user count and document volume

**Phase 3: General Availability (Month 4+)**
- Self-service signup for smaller teams, enterprise sales motion for large orgs
- Tiered pricing: Starter ($500/mo), Professional ($2,000/mo), Enterprise (custom)
- V2 features: SSO, advanced analytics, local model support

**Success Metrics by Phase:**
- Beta: 1 case study with >85% accuracy, >10x time savings
- Limited Launch: 5 paying customers, $10k MRR, <10% churn
- GA: 20 customers, $50k MRR, product-market fit validated

---

**End of PRD**