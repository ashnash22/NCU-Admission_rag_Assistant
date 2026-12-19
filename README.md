<div align="center">

![NCU Admission Intelligence Assistant Banner](docs/assets/banner.png)

# NCU Admission Intelligence Assistant

**AI-Powered Admission Information Retrieval Using Retrieval-Augmented Generation**

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Backend-Flask%20REST%20API-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![React 18](https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Qdrant](https://img.shields.io/badge/Vector%20DB-Qdrant-DC244C)](https://qdrant.tech/)
[![BGE-M3](https://img.shields.io/badge/Embeddings-BAAI%2Fbge--m3-0EA5E9)](https://huggingface.co/BAAI/bge-m3)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)](LICENSE)

*An end-to-end, source-grounded Retrieval-Augmented Generation (RAG) system combining hybrid dense + sparse search, policy-aware table chunking, and strict citation verification for university admission intelligence.*

</div>

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement & Why This Project Is Needed](#2-problem-statement--why-this-project-is-needed)
3. [Key Features](#3-key-features)
4. [Technology Stack](#4-technology-stack)
5. [System Architecture](#5-system-architecture)
6. [Complete RAG Pipeline](#6-complete-rag-pipeline)
   - [Data Ingestion & Preprocessing](#61-data-ingestion--preprocessing)
   - [Intelligent Chunking Methodology](#62-intelligent-chunking-methodology)
   - [Embeddings & Hybrid Vector Retrieval](#63-embeddings--hybrid-vector-retrieval)
   - [LLM-Based Response Generation & Citation Verification](#64-llm-based-response-generation--citation-verification)
7. [Project Directory Structure](#7-project-directory-structure)
8. [Installation & Environment Configuration](#8-installation--environment-configuration)
9. [Running the Application Locally](#9-running-the-application-locally)
10. [Sample Queries & Output Format](#10-sample-queries--output-format)
11. [Application Screenshots](#11-application-screenshots)
12. [Testing & Evaluation Results](#12-testing--evaluation-results)
13. [Limitations & Future Improvements](#13-limitations--future-improvements)
14. [Documentation Index](#14-documentation-index)
15. [Contributing, License & Author](#15-contributing-license--author)

---

## 1. Project Overview

The **NCU Admission Intelligence Assistant** retrieves and synthesizes verified, source-cited answers to prospective student queries about The NorthCap University (NCU), Gurugram (Academic Session **2026–27**). Built atop four official school admission policies (**SOET**, **SOB**, **SOL**, and **SOM&LS**), it enforces strict source provenance, verifies every cited chunk ID and document name post-generation, and abstains transparently whenever evidence is missing or out of scope.

---

## 2. Problem Statement & Why This Project Is Needed

University admission policies are spread across multi-page PDFs containing dense eligibility rules, multi-column fee matrices, scholarship CGPA renewal clauses, and UGC refund timelines. Generic LLM chatbots and naive RAG prototypes suffer from three critical failure modes in this domain:

1. **Table & Clause Fragmentation:** Fixed-size character splitting separates tuition figures from programme rows and severs conditional clauses (e.g., *"rounding of marks is not permitted"*).
2. **Lexical Acronym Blindness:** Pure dense embeddings struggle with exact exam acronyms (`CLAT`, `AILET`, `CUET`, `GATE`, `NIMCET`) and Indian currency formatting (`₹3,27,500`).
3. **Unverified Hallucinations:** Unconstrained models fabricate fee numbers, invent non-existent programmes, or cite nonexistent policy documents.

This project addresses all three through **dual-layer table-aware chunking**, **Weighted Reciprocal Rank Fusion (Qdrant `BAAI/bge-m3` + `BM25Okapi`)**, **XML-isolated evidence framing**, **pre-generation sufficiency gating**, and **post-generation citation validation**.

---

## 3. Key Features

- **Hybrid Retrieval Engine:** Combines 1024-dimensional `BAAI/bge-m3` cosine similarity in **Qdrant** (`w = 0.65`) with **BM25Okapi** (`w = 0.35`, `k1 = 1.5`, `b = 0.75`) via Weighted RRF (`k = 60`, 30-candidate pool per branch).
- **Policy & Dual-Layer Table Chunking:** 378 unified chunks (narrative clauses, 55 dual-layer Markdown + Natural Language tables, and hierarchical macro-parents) with zero empty chunks and zero broken parent links.
- **Strict Source Provenance & Citation Validation:** Enforces a 4-policy allowlist (`source_policy_law.txt`, `source_policy_sob.txt`, `source_policy_soet.txt`, `source_policy_som.txt`) and rejects LLM outputs containing fabricated chunk IDs or unverified filenames.
- **Deterministic Abstention & Safety Gateways:** Blocks unsupported programmes (e.g., MBBS, BArch), out-of-scope entities, out-of-horizon years, and prompt-injection payloads with structured JSONL security audit logging.
- **Provider-Agnostic LLM Layer:** Supports Google Gemini (`GeminiProvider`), local Ollama (`OllamaProvider` with CPU-aware context budgeting), OpenAI-compatible APIs, HuggingFace Transformers, and deterministic `MockLLMProvider` for offline CI.
- **Full-Stack Web Portal:** Flask REST API with RBAC, sliding-window rate limiting, and a React 18 / TypeScript / Vite UI featuring Multi-Turn Assistant, Programme Explorer, Fees & Scholarships Schedule, Eligibility Checker, Requirements Checklist, and Admin Monitor.

---

## 4. Technology Stack

| Layer | Technologies |
|---|---|
| **Language & Runtime** | Python 3.12, TypeScript 5.4, Node.js 20+ |
| **Embeddings & Retrieval** | `BAAI/bge-m3` (`FlagEmbedding` / `sentence-transformers`), `qdrant-client` (Local Persistent Cosine Index), `BM25Okapi`, Weighted RRF |
| **LLM Providers** | `google-genai` (Gemini), Ollama REST Chat API (`llama3.2:3b`), OpenAI-compatible REST, HuggingFace `transformers` |
| **Backend & Security** | Flask, Waitress / Gunicorn WSGI, env-driven RBAC, Sliding-Window Rate Limiter, Prompt-Injection Sanitizer, Nginx |
| **Frontend** | React 18, React Router v6, Vite 5, Lucide Icons |
| **Ingestion & Parsing** | PyMuPDF (`fitz`), BeautifulSoup4, Tesseract OCR (`pytesseract`), Playwright, SQLite (WAL mode), Pydantic |
| **Testing & CI** | Pytest, GitHub Actions (`ci.yml`) |

---

## 5. System Architecture

```mermaid
flowchart TB
    subgraph Client["Presentation Layer"]
        ReactUI["React 18 + TypeScript SPA<br/>(src/static)"]
        APIConsumer["REST / CLI Clients"]
    end

    subgraph Gateway["Security & Reverse Proxy"]
        Nginx["Nginx Reverse Proxy<br/>(TLS + Rate Limiting)"]
        SecMW["Flask Security Middleware<br/>(RBAC, Rate Limiter, Injection Guard, Scrubber)"]
    end

    subgraph Backend["Application Layer (src/api)"]
        Flask["Flask REST Server (app.py / wsgi.py)"]
        Svc["AdmissionApiService<br/>(Session Locks & Bounded Metrics)"]
    end

    subgraph RAG["RAG Engine (scripts/fresh_pipeline & scripts/task5)"]
        Conv["ConversationManager"]
        RetAdapter["ProductionRetrievalAdapter"]
        Hybrid["ProductionHybridRetriever<br/>(Weighted RRF: 0.65 Dense + 0.35 Sparse)"]
        Val["EvidenceValidator & CitationValidator"]
        Gen["AnswerGenerator & LLM Provider"]
    end

    subgraph Store["Knowledge & Index Layer (data/)"]
        Qdrant[("Qdrant Vector Store<br/>ncu_admission_policy_v2 (378 x 1024-d)")]
        BM25[("BM25Okapi Index<br/>production_bm25_index.json")]
        Chunks[("Unified Chunks<br/>all_chunks_unified.jsonl")]
    end

    ReactUI --> Nginx
    APIConsumer --> Nginx
    Nginx --> SecMW
    SecMW --> Flask
    Flask --> Svc
    Svc --> Conv
    Conv --> RetAdapter
    RetAdapter --> Hybrid
    Hybrid --> Qdrant
    Hybrid --> BM25
    Hybrid --> Chunks
    RetAdapter --> Val
    Val --> Gen
```

> Deep-dive documentation: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

---

## 6. Complete RAG Pipeline

### 6.1 Data Ingestion & Preprocessing

- **Ingestion (`ingestion/`):** Crawls and parses official policy PDFs and HTML pages using PyMuPDF (`fitz`), BeautifulSoup4, `PolicyTableParser`, and optional Tesseract OCR (`ocr_processor.py`), backed by SHA-256 hash checkpointing in SQLite (`WAL` mode) and atomic file writes.
- **Preprocessing (`preprocessing/`):** Applies Unicode `NFC` normalization, ligature expansion, broken line-wrap repair, Indian currency standardization (`₹` / `INR` / `Rs.`), canonical programme alias mapping (`CourseAliasResolver`), and multi-level duplicate analysis.
- **Active Corpus:** Scoped exclusively to the four approved 2026–27 policies (`source_policy_law.txt`, `source_policy_sob.txt`, `source_policy_soet.txt`, `source_policy_som.txt`).

> Detailed documentation: [docs/DATA_PROCESSING.md](docs/DATA_PROCESSING.md)

### 6.2 Intelligent Chunking Methodology

- **Policy-Aware Atomic Rules (`18_generate_policy_chunks.py`):** Splits text only at major section/form headings, preserving complete eligibility rules, fee clauses, scholarship criteria, and statutory undertakings with `[School - Academic Year 2026-27 | Section]` context prefixes.
- **Dual-Layer Table Chunks (`19_generate_table_aware_chunks.py`):** All **55 tables** retain both the structured Markdown matrix and a denormalized Natural Language representation (`0` missing NL descriptions).
- **Parent-Child Hierarchy (`20_build_parent_child_relationships.py`):** Links granular child clauses and table chunks to topic-level macro parent chunks (`PAR_*`), yielding **378 verified chunks** with `0` empty chunks and `0` broken parent links.

> Detailed documentation: [docs/CHUNKING_STRATEGY.md](docs/CHUNKING_STRATEGY.md)

### 6.3 Embeddings & Hybrid Vector Retrieval

- **Dense Vector Index:** `BAAI/bge-m3` encodes chunks into 1024-dimensional unit L2-normalized vectors stored in Qdrant collection `ncu_admission_policy_v2` (`Distance.COSINE`, deterministic UUIDv5 IDs, 6 indexed payload fields).
- **Sparse Lexical Index:** `BM25Okapi` (`k1=1.5`, `b=0.75`) over domain-aware regex tokens (`[a-zA-Z0-9₹%]+`) with abbreviation expansion (`cse` → `computer science`, `ece` → `electronics communication`).
- **Weighted RRF Fusion (`hybrid_retriever.py`):** Fetches `top_k = max(30, 2 * top_k)` candidates from both Qdrant and BM25 and fuses rankings with $k=60$, $w_{\text{dense}}=0.65$, $w_{\text{sparse}}=0.35$.

> Detailed documentation: [docs/VECTOR_DATABASE.md](docs/VECTOR_DATABASE.md)

### 6.4 LLM-Based Response Generation & Citation Verification

1. **Follow-Up Resolution (`ConversationManager`):** Tracks active programme context across turns and rewrites elliptical follow-ups (e.g., *"What about scholarships?"* → *"What about scholarships? for BTech CSE"*).
2. **Sufficiency Gate (`EvidenceValidator`):** Rejects prompt-injection strings, unsupported programmes, out-of-scope entities, out-of-horizon years, and non-substantive chunks prior to LLM invocation.
3. **Context Framing (`GenerationContextAssembler`):** Wraps chunks in untrusted `<retrieved_evidence>` XML tags within provider-aware budgets (`8,000` tokens / `10` chunks for cloud LLMs; `2,500` tokens / `4` chunks for local CPU Ollama).
4. **Post-Generation Citation Check (`CitationValidator`):** Scans generated text for explicit chunk IDs and filenames; any unretrieved chunk ID or unapproved file triggers deterministic rejection.

> Detailed documentation: [docs/RAG_PIPELINE.md](docs/RAG_PIPELINE.md)

---

## 7. Project Directory Structure

```text
Admission/
├── .github/                      # Issue templates, PR template, GitHub Actions CI workflow
├── data/
│   ├── admission_policies/       # 378 unified chunks, BGE-M3 embeddings (.npy), eval datasets
│   ├── ncu_raw/admission_policies/ # Extracted 2026-27 policy texts & structured records
│   ├── retrieval/                # Production BM25Okapi index & manifests
│   └── vector_store/qdrant/      # Persistent Qdrant collection (ncu_admission_policy_v2)
├── docs/                         # Architecture, RAG, Chunking, Vector DB, API, Eval & Security docs
│   └── assets/                   # Project banner (SVG/PNG) & social preview
├── frontend/                     # React 18 + TypeScript + Vite source application
├── ingestion/                    # Resumable HTML/PDF/OCR ingestion package
├── nginx/                        # Production Nginx reverse-proxy & TLS configuration
├── preprocessing/                # Cleaning, normalization, alias & consistency validation
├── reports/                      # Audit logs, evaluation reports & archived milestone docs
├── screenshots/                  # Genuine application UI screenshots
├── scripts/
│   ├── fresh_pipeline/           # Chunking, Qdrant/BM25 build, hybrid retrieval adapter
│   ├── task3/                    # BGE-M3 embedding wrapper & Qdrant indexer utilities
│   ├── task4/                    # Modular retrieval & query understanding utilities
│   ├── task5/                    # AnswerGenerator, LLM providers, validators, prompts
│   └── task9/                    # Experimental deep synthesis & coverage evaluator
├── src/
│   ├── api/                      # Flask REST API (app.py, service.py, wsgi.py, main.py)
│   ├── reliability/              # CircuitBreaker utility
│   ├── security/                 # Env-driven RBAC, rate limiter, sanitizer, headers, audit
│   └── static/                   # Compiled production frontend served by Flask
├── tests/                        # Unit, integration, preprocessing, RAG, API & security tests
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── PROJECT_AUDIT.md
├── README.md
└── requirements.txt
```

---

## 8. Installation & Environment Configuration

### Prerequisites
- Python **3.12+**
- Node.js **20+** & npm (only required if modifying/rebuilding the React frontend)
- *(Optional)* [Ollama](https://ollama.com/) for local offline inference, or a Google Gemini / OpenAI API key

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/MayankNarang0605/ncu-admission-rag-assistant.git
cd ncu-admission-rag-assistant

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env and set GEMINI_API_KEY (or configure LLM_PROVIDER=ollama / mock)
```

<details>
<summary><strong>Environment Variables Reference (.env.example)</strong></summary>

| Variable | Default | Description |
|---|---|---|
| `NCU_LLM_PROVIDER` / `LLM_PROVIDER` | `gemini` | Active backend: `gemini`, `ollama`, `openai`, `huggingface`, or `mock` |
| `GEMINI_API_KEY` | — | Google Gemini API key (required when `LLM_PROVIDER=gemini`) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model ID |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama server URL |
| `OLLAMA_MODEL` | `llama3.2:3b` | Local Ollama model tag |
| `OLLAMA_MAX_CONTEXT_TOKENS` | `2500` | Prompt context token budget for CPU inference |
| `NCU_API_KEY_ADMIN` | *(empty)* | Optional comma-separated keys for `ADMINISTRATOR` RBAC role |
| `CORS_ALLOWED_ORIGINS` | `http://127.0.0.1:3000` | Allowed CORS origin |

</details>

---

## 9. Running the Application Locally

### Start the Full-Stack Server (Flask API + Built Frontend)

```bash
python src/api/main.py --host 127.0.0.1 --port 8000
```

Open **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)** in your browser.

- **Health Check:** `GET http://127.0.0.1:8000/health`
- **Offline / No-API-Key Mode:** Set `NCU_LLM_PROVIDER=mock` and `LLM_PROVIDER=mock` in `.env` to test full Qdrant + BM25 hybrid retrieval and UI workflows without external LLM calls.

### Optional: Frontend Hot-Reload Development Server

```bash
cd frontend
npm install
npm run dev
# Runs Vite dev server on http://127.0.0.1:3000 with proxy to :8000
```

### Production WSGI / Docker

```bash
# Waitress (Windows/Linux):
waitress-serve --host=127.0.0.1 --port=8000 src.api.wsgi:application

# Docker Compose:
docker compose up --build
```

---

## 10. Sample Queries & Output Format

### Request (`POST /api/v1/query`)

```json
{
  "query": "What is the total annual fee for B.Tech Computer Science and Engineering at NCU for AY 2026-27? Give the tuition fee and development fee separately.",
  "programme": "BTech CSE",
  "top_k": 5,
  "retrieval_mode": "hybrid"
}
```

### Real Grounded Response (Observed from `gemini-2.5-flash` in `data/real_llm_eval_25_results.json`)

```json
{
  "query": "What is the total annual fee for B.Tech Computer Science and Engineering at NCU for AY 2026-27? Give the tuition fee and development fee separately.",
  "category": "FEE_STRUCTURE",
  "abstained": false,
  "grounding_score": 1.0,
  "model_used": "gemini-2.5-flash",
  "provider_used": "GeminiProvider",
  "answer": "For the Bachelor of Technology in Computer Science & Engineering (BTech-CSE) 4-Year undergraduate programme at The NorthCap University (NCU), Gurugram, for the Academic Year 2026-27:\n\nFor resident Indian students:\n* The Annual Tuition Fee is INR 2,62,000 [Source: source_policy_soet.txt, §General Policy, Page 13; source_policy_soet.txt, §Table 15.1, Page 13].\n* The Annual Development Fee is INR 65,500 [Source: source_policy_soet.txt, §General Policy, Page 13; source_policy_soet.txt, §Table 15.1, Page 13].\n* The Total Annual Fee is INR 3,27,500/- per year, payable in two equal bi-annual semester installments of INR 1,63,750 in advance.",
  "citations": [
    {
      "source_file": "source_policy_soet.txt",
      "section": "Table 15.1: School of Engineering & Technology Annual Fee Structure (Academic Year 2026-27, in INR)",
      "page": 13,
      "academic_year": "2026-27",
      "chunk_id": "TAB_SOET_POLICY_2026_T15_1_P13"
    }
  ]
}
```

> Full REST API reference: [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)

---

## 11. Application Screenshots

All screenshots below were captured directly from the running Flask + React application (`http://127.0.0.1:8000`).

| Portal Dashboard | AI Admission Assistant |
|---|---|
| ![Portal Dashboard](screenshots/01_home_dashboard.png) | ![AI Assistant Query & Response](screenshots/02_assistant_query_response.png) |

| Expandable Verified Citations | Programme Explorer |
|---|---|
| ![Retrieved Source Citations](screenshots/03_retrieved_citations.png) | ![Programme Explorer](screenshots/04_programme_explorer.png) |

| Policy-Grounded Fee Schedule | Deterministic Eligibility Checker |
|---|---|
| ![Fees & Scholarships Schedule](screenshots/05_fees_schedule.png) | ![Eligibility Checker](screenshots/06_eligibility_checker.png) |

---

## 12. Testing & Evaluation Results

### Retrieval Benchmarks (`TASK5_RETRIEVAL_BENCHMARK_REPORT.md` — 64 Questions, 378 Chunks)

| Retrieval Modality | Recall@5 | Recall@10 | MRR | Precision@5 | Mean Latency |
|---|---:|---:|---:|---:|---:|
| **Dense (`BAAI/bge-m3` / Qdrant)** | 92.2% | 93.8% | 0.849 | 75.0% | 12.77 ms |
| **Sparse (`BM25Okapi`)** | 96.9% | 96.9% | 0.958 | 85.0% | 0.79 ms |
| **Hybrid Weighted RRF (`0.65` / `0.35`)** | **96.9%** | **96.9%** | **0.941** | **85.3%** | **13.64 ms** |

### Real LLM End-to-End Evaluation (`data/real_llm_eval_25_results.json` & `data/task631_checkpoint.json`)
- **Google Gemini (`gemini-2.5-flash`):** Across 25 admission questions (`FEES`, `ELIGIBILITY`, `SCHOLARSHIPS`, `DOCUMENTS`, `MULTI_PART`), **7 passed (`>= 0.70`)**, **10 scored partial (`0.40–0.69`)**, and **8 failed (`< 0.40`)** (mean score `0.543/1.000`). In the checkpointed run (`task631_checkpoint.json`), 6 of the later questions (`Q19–Q24`) failed specifically due to **Gemini free-tier `429` rate limits**, which the system converted cleanly into service-error abstentions with zero mock fallback and zero legacy fee leakage.
- **Local Ollama (`llama3.2:3b`, CPU-only 4-core / 7.77 GB RAM):** Passed `Q01` (`1.00` score, exact SOET Table 15.1 breakdown) in `173.31s` (`1906` prompt tokens).

### Automated Test Execution

See [docs/EVALUATION.md](docs/EVALUATION.md) for detailed evaluation metrics and CI configuration in [.github/workflows/ci.yml](.github/workflows/ci.yml).

```bash
pytest -v -m "not integration" tests/task5 tests/test_api_security.py tests/test_preprocessing.py tests/test_html_and_tables.py
```

---

## 13. Limitations & Future Improvements

- **Multi-Part Query Decomposition:** Complex compound queries spanning multiple policy sections (e.g., eligibility + fees + documents in one turn) achieved lower end-to-end scores when evidence spanned >4 chunks or exceeded free-tier LLM rate limits. Adding query decomposition and cross-encoder reranking (`cross-encoder/ms-marco-MiniLM-L-6-v2`) with GPU acceleration is a natural next step.
- **Local Qdrant File Locking:** Embedded Qdrant (`QdrantClient(path=...)`) holds an exclusive OS file lock on `.lock`, limiting single-process multi-worker WSGI scaling. Production multi-worker deployments should run Qdrant as a standalone server (`QDRANT_HOST` / `QDRANT_PORT`).
- **CPU Inference Latency for Local LLMs:** Running `llama3.2:3b` on CPU-only hardware takes ~173s per RAG prompt; GPU inference or vLLM/cloud APIs are recommended for interactive latency.
- **Dynamic Programme Catalogue API:** `/api/v1/programmes` currently serves a structured dictionary curated from the 4 policies; generating it directly from `admission_policies_structured.json` would eliminate manual synchronization.

---

## 14. Documentation Index

| Document | Description |
|---|---|
| [PROJECT_AUDIT.md](PROJECT_AUDIT.md) | Full 20-area engineering, RAG, security, and test audit |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture, component mapping, and deployment topology |
| [docs/RAG_PIPELINE.md](docs/RAG_PIPELINE.md) | End-to-end retrieval, sufficiency gating, and grounded synthesis |
| [docs/DATA_PROCESSING.md](docs/DATA_PROCESSING.md) | HTML/PDF/OCR ingestion, text cleaning, and normalization |
| [docs/CHUNKING_STRATEGY.md](docs/CHUNKING_STRATEGY.md) | Policy-aware chunking, dual-layer tables, and parent-child linkage |
| [docs/VECTOR_DATABASE.md](docs/VECTOR_DATABASE.md) | `BAAI/bge-m3` embeddings, Qdrant schema, BM25, and Weighted RRF |
| [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) | REST endpoints, request/response schemas, and error codes |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Retrieval benchmarks, Gemini/Ollama evaluations, and quality findings |
| [docs/SECURITY.md](docs/SECURITY.md) | Threat model, env-driven RBAC, rate limiting, and audit logging |

---

## 15. Contributing, License & Author

- **Contributions:** Please read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before opening a pull request.
- **Security:** See [SECURITY.md](SECURITY.md) for responsible disclosure guidelines.
- **License:** Distributed under the [MIT License](LICENSE).

### Author

**Mayank Narang**  
AI & NLP Engineering Portfolio Project  
GitHub: [@MayankNarang0605](https://github.com/MayankNarang0605)
