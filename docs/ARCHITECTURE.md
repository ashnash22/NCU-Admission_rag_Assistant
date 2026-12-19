# System Architecture — NCU Admission Intelligence Assistant

## 1. Architectural Overview

The **NCU Admission Intelligence Assistant** is a production-oriented Retrieval-Augmented Generation (RAG) platform designed for accurate, verifiable, and source-grounded retrieval of The NorthCap University (NCU), Gurugram admission policies (Academic Year 2026–27).

The system separates responsibilities across five distinct layers:
1. **Offline Data Ingestion & Preprocessing (`ingestion/`, `preprocessing/`):** Extracts raw HTML/PDF policy documents with SQLite WAL checkpointing, OCR fallback, Unicode/currency normalization, and cross-document consistency auditing.
2. **Policy-Aware Chunking & Dual-Index Storage (`scripts/fresh_pipeline/`, `data/`):** Builds 378 hierarchical policy and dual-layer table chunks, generates 1024-dimensional `BAAI/bge-m3` dense embeddings, indexes vectors into local persistent **Qdrant** (`ncu_admission_policy_v2`), and builds a serialized **BM25Okapi** sparse lexical index.
3. **Hybrid Retrieval & Grounded Synthesis (`scripts/fresh_pipeline/`, `scripts/task5/`):** Combines Qdrant dense cosine search and BM25 sparse search via Weighted Reciprocal Rank Fusion (RRF), validates evidence sufficiency and source provenance, enforces XML context boundaries, synthesizes answers via a provider-agnostic LLM interface, and verifies citations against retrieved chunks.
4. **Hardened Flask REST API (`src/api/`, `src/security/`, `src/reliability/`):** Exposes REST endpoints protected by env-driven RBAC, sliding-window rate limiting, prompt-injection filtering, output scrubbing, security headers, and JSONL audit logging.
5. **React 18 + TypeScript SPA (`frontend/`, served via `src/static/`):** Provides an interactive multi-turn AI Assistant with inline citation cards, Programme Explorer, Fees & Scholarships schedule, Eligibility Checker, Requirements Checklist, and Admin Governance Monitor.

---

## 2. Overall System Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Client & Presentation Layer"]
        UI["React 18 + TypeScript SPA<br/>(Vite Build in src/static)"]
        RESTClient["External API / CLI Consumers"]
    end

    subgraph Edge["Reverse Proxy & Security Gateway"]
        Nginx["Nginx Reverse Proxy<br/>(TLS, Rate Limit 60r/m, Security Headers)"]
        SecMW["Flask Security Middleware<br/>(RBAC, Sliding-Window Limiter, Injection Filter, Scrubber)"]
    end

    subgraph Backend["Application & Orchestration Layer (src/api)"]
        FlaskApp["Flask API Server<br/>(app.py / wsgi.py)"]
        Svc["AdmissionApiService<br/>(Thread-Safe Session Locks, Bounded Metrics)"]
        AuditLog["Security Audit & Feedback Logs<br/>(reports/task7, reports/task7_5)"]
    end

    subgraph RAG["RAG Engine (scripts/fresh_pipeline & scripts/task5)"]
        ConvMgr["ConversationManager<br/>(Follow-Up Rewrite & Programme Tracking)"]
        Adapter["ProductionRetrievalAdapter<br/>(Intent Detection & Provenance Filter)"]
        Hybrid["ProductionHybridRetriever<br/>(Weighted RRF: 0.65 Dense + 0.35 Sparse)"]
        Val["EvidenceValidator & ConflictDetector<br/>(Sufficiency Gate & Sanitization)"]
        Gen["AnswerGenerator & ContextAssembler<br/>(XML Context Isolation & CitationValidator)"]
    end

    subgraph Storage["Knowledge & Index Layer (data/)"]
        Qdrant[("Qdrant Local Vector Store<br/>(ncu_admission_policy_v2: 378 x 1024-d)")]
        BM25[("BM25Okapi Index<br/>(production_bm25_index.json)")]
        Chunks[("Unified Chunk Store<br/>(all_chunks_unified.jsonl)")]
    end

    subgraph Models["Embedding & LLM Providers"]
        BGE["BAAI/bge-m3 Embedding Model<br/>(FlagEmbedding / SentenceTransformers)"]
        LLM["LLM Provider Abstraction<br/>(Gemini / Ollama / OpenAI / HF / Mock)"]
    end

    UI --> Nginx
    RESTClient --> Nginx
    Nginx --> SecMW
    SecMW --> FlaskApp
    FlaskApp --> Svc
    SecMW --> AuditLog

    Svc --> ConvMgr
    ConvMgr --> Adapter
    Adapter --> Hybrid
    Adapter --> BGE
    Hybrid --> Qdrant
    Hybrid --> BM25
    Hybrid --> Chunks
    Adapter --> Val
    Val --> Gen
    Gen --> LLM
```

---

## 3. Component Mapping to Repository Paths

| Layer | Module / Path | Responsibility |
|---|---|---|
| **Web API** | `src/api/app.py`, `src/api/service.py`, `src/api/wsgi.py`, `src/api/main.py` | Flask endpoints, request validation, session locking, metrics, SPA delivery |
| **Security** | `src/security/rbac.py`, `rate_limiter.py`, `sanitizer.py`, `headers.py`, `audit.py` | Env-driven RBAC, sliding-window rate limits, injection detection, output scrubbing |
| **Reliability** | `src/reliability/circuit_breaker.py` | CLOSED / OPEN / HALF_OPEN circuit breaker utility |
| **Retrieval** | `scripts/fresh_pipeline/retrieval_adapter.py`, `hybrid_retriever.py` | Tokenization, acronym expansion, BGE-M3 query encoding, Qdrant + BM25 RRF fusion |
| **Embeddings** | `scripts/task3/embedding_model.py`, `scripts/task3/transformers_compat.py` | `BAAI/bge-m3` loader with FlagEmbedding / SentenceTransformers fallback |
| **Generation** | `scripts/task5/answer_generator.py`, `context_assembler.py`, `evidence_validator.py`, `citation_validator.py`, `llm_provider.py`, `conversation_manager.py` | Grounded RAG orchestration, XML prompt framing, provider abstraction, citation checks |
| **Ingestion** | `ingestion/` (`cli.py`, `pdf_extractor.py`, `html_extractor.py`, `ocr_processor.py`, `state_store.py`) | Resumable crawl/extraction pipeline with SQLite WAL state and OCR fallback |
| **Preprocessing** | `preprocessing/` (`pipeline.py`, `text_cleaner.py`, `text_normalizer.py`, `consistency_validator.py`) | Text cleaning, currency/year normalization, duplicate & conflict detection |
| **Frontend** | `frontend/src/` (`pages/`, `components/`, `services/api.ts`) | React 18 UI compiled to `src/static/` |

---

## 4. Deployment & Runtime Topology

- **Local Development:** Flask (`python src/api/main.py` on port `8000`) serves both the REST API and compiled SPA, or runs alongside Vite (`npm run dev` on port `3000`) which proxies `/api` and `/health` to `:8000`.
- **Containerized / WSGI Production:** `Dockerfile` uses a multi-stage `python:3.12-slim` build running as non-root user `ncurag` via `src/api/wsgi.py`. `docker-compose.yml` mounts `data/vector_store` (`rw` for embedded Qdrant `.lock`), `data/admission_policies` (`ro`), `data/retrieval` (`ro`), and `reports` (`rw`), exposing port `8000`. `nginx/ncu_admission.conf` terminates TLS and proxies requests with 100 KB max payload enforcement.
