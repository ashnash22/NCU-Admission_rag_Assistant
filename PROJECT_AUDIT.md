# Project Audit Report — NCU Admission Intelligence Assistant

**Repository Audited:** `Admission/` (`e:\Admission Rag\Admission`)  
**Audit Date:** 2026-12-07  
**Scope:** End-to-end codebase, RAG pipeline, ingestion/preprocessing, vector store, backend API, React frontend, security, dependencies, tests, documentation, and operational readiness.

---

## Executive Summary

The **NCU Admission Intelligence Assistant** is a multi-stage, source-grounded Retrieval-Augmented Generation (RAG) system built for The NorthCap University (NCU), Gurugram (Academic Year 2026–27). Unlike a minimal wrapper chatbot, the repository implements genuine hybrid retrieval (**BAAI/bge-m3** 1024-dim dense vectors in local **Qdrant** + **BM25Okapi** sparse lexical index combined via **Weighted Reciprocal Rank Fusion**), multi-provider LLM abstraction (**Google Gemini**, **Ollama**, **OpenAI-compatible**, **HuggingFace**, and deterministic **Mock**), prompt-injection defense, citation verification, a Flask REST API, and a React 18 / TypeScript / Vite frontend.

However, the repository accumulated substantial **architectural drift, legacy task clutter, hardcoded security credentials, frontend/backend data mismatches, broken/stale tests, and outdated documentation** across iterative task milestones (Tasks 1–9). Every finding below is verified directly against the actual source files and execution outputs.

### Audit Scorecard by Area

| # | Audit Area | Status | Highest Severity | Key Summary |
|---:|---|---|---:|---|
| 1 | Overall Project Architecture | Functional but fragmented | **MEDIUM** | Core app spans `src/`, `scripts/fresh_pipeline/`, `scripts/task3/`, `scripts/task5/`, `frontend/`; legacy `task2/`, `task4/`, `task8/`, `task9/`, `step1/`, `step2/` coexist in `scripts/`. |
| 2 | Backend Implementation (`src/api/`) | Operational with gaps | **HIGH** | `/api/v1/programmes` & `/api/v1/conflicts` are hardcoded; `/api/v1/feedback` crashes if `reports/task7_5/` is absent; `CircuitBreaker` is unused. |
| 3 | Frontend Implementation (`frontend/`) | Broken data & leaked keys | **CRITICAL** | `LoginModal.tsx` exposes admin keys in client code/placeholder; `Fees.tsx` & `Programmes.tsx` show scrambled fees & phantom `2,95,000` conflicts. |
| 4 | RAG Pipeline | Working hybrid core | **HIGH** | `ProductionRetrievalAdapter` + `AnswerGenerator` work, but `AnswerGenerator(retrieval_pipeline=None)` ignores `None` and triggers a 2 GB model load + Qdrant file lock crash. |
| 5 | Document Ingestion (`ingestion/`) | Modular & well-structured | **MEDIUM** | Complete SQLite-checkpointed HTML/PDF/OCR pipeline, but `requirements.txt` omits its dependencies (`fitz`, `bs4`, `PIL`, `pydantic`, `requests`, `pytesseract`, `playwright`). |
| 6 | Text Extraction & Cleaning | Solid | **LOW** | Unicode NFC, ligature expansion, HTML entity decoding, hyphenation & page artifact repair verified in `preprocessing/` & `ingestion/`. |
| 7 | Chunking Strategy | Dual-layer table-aware | **LOW** | 378 chunks (policy + dual-layer Markdown/NL tables + macro parents) in `data/admission_policies/chunks/all_chunks_unified.jsonl`. |
| 8 | Embedding Generation | Verified `BAAI/bge-m3` | **LOW** | 378 × 1024 unit-L2 normalized float32 vectors (`chunk_embeddings.npy`); CPU load takes ~10–30s per instantiation. |
| 9 | Vector Database (`Qdrant`) | Local file-lock risk | **HIGH** | `ncu_admission_policy_v2` (378 points, Cosine) works, but local `QdrantClient(path=...)` holds an OS `.lock`, crashing multi-instance tests/processes. |
| 10 | Semantic & Hybrid Retrieval | Verified strong recall | **MEDIUM** | Weighted RRF (`0.65` dense / `0.35` sparse, `k=60`, candidate pool `30/30`); two Task 5 reports cite slightly different benchmark numbers (`92.2%` vs `96.9%` R@5). |
| 11 | LLM Integration & Prompts | Multi-provider with drift | **MEDIUM** | `GeminiProvider` and `OllamaProvider` work; `MockLLMProvider` still injects legacy `2,95,000` conflict strings removed in Task 6.2. |
| 12 | Grounded Answer Generation | Good abstention guards | **MEDIUM** | Strict XML boundary isolation + unsupported-course/year abstention; `Task 9` `DeepAnswerSynthesizer` is not wired into `src/api/service.py`. |
| 13 | Source Attribution & Citations | **Regex bypass bug** | **HIGH** | `CitationValidator` regexes only catch `_P\d+_` chunk IDs and `source_policy_*.txt|pdf` filenames, missing fabricated citations like `fabricated_brochure_2026.pdf`. |
| 14 | Error Handling & Reliability | Partial | **MEDIUM** | `LLMAuthError` / `LLMTimeoutError` / `LLMProviderUnavailableError` handled cleanly, but `src/reliability/circuit_breaker.py` is never wired into API or LLM calls. |
| 15 | Config & Environment Variables | Incomplete templates | **HIGH** | `.env` contains a real `GEMINI_API_KEY`; `.env.production.example` omits `GEMINI_*`/`NCU_LLM_PROVIDER`; `rbac.py` & `rate_limiter.py` ignore env vars. |
| 16 | Data Storage & Management | Heavy backup bloat | **HIGH** | `backups/` (59.5 MB), `SOM-Policy.pdf` (52.2 MB), `data/backups/`, `scratch/` (1.2 MB), and stale `data/qdrant_db/` clutter workspace; `.dockerignore` missing. |
| 17 | Testing & Evaluation | **Decayed test suite** | **HIGH** | Baseline runs produced 5 failures + 2 errors in `tests/task5/` and 5 failures + 10 errors across `task4`/`task9`/`test_task2_*`; frontend has 0 tests and `vitest` is not installed. |
| 18 | Performance & Optimization | Unbounded memory & CPU | **MEDIUM** | `_sessions` and `_latencies` in `AdmissionApiService` and `_history` in `SlidingWindowRateLimiter` grow unboundedly; CPU Ollama inference takes ~173s for Q01. |
| 19 | Security & Privacy | **Critical credential leaks** | **CRITICAL** | Hardcoded admin keys in `rbac.py` & `LoginModal.tsx`; wildcard CORS (`*`) + `unsafe-inline` CSP; missing `.dockerignore` risks baking `.env` into Docker images. |
| 20 | Dependency Management | Incomplete & broken venv | **HIGH** | `venv/` points to another user's local Python (`C:\Users\Ashna\...`); `requirements.txt` omits ingestion, WSGI (`waitress`/`gunicorn`), and `pytest` plugins. |

---

## Detailed Findings & Remediation Plan

### 1. Security & Credential Findings (CRITICAL / HIGH)

1. **[CRITICAL] Hardcoded Admin API Keys in Frontend Bundle (`frontend/src/pages/LoginModal.tsx`)**
   - **Finding:** Lines 21–22 and 62 of `frontend/src/pages/LoginModal.tsx` hardcode `'ncu-admin-prod-2026'` and `'adm_sec_admin_key_2026'` directly in React source code, including inside the password input placeholder (`placeholder="Enter X-API-Key (e.g. ncu-admin-prod-2026)"`). Vite compiles these strings into `src/static/assets/index-*.js`, exposing administrator credentials to any anonymous browser user.
   - **Remediation:** Remove all hardcoded key checks and key examples from `LoginModal.tsx`; validate roles server-side (or via a lightweight `/api/v1/auth/role` check / status feedback) and rebuild `src/static/`.

2. **[CRITICAL] Hardcoded Default Credentials & Ignored Env Vars in RBAC (`src/security/rbac.py`)**
   - **Finding:** `DEFAULT_KEY_ROLE_MAP` (lines 29–34) hardcodes `"adm_sec_admin_key_2026"`, `"ncu-admin-prod-2026"`, `"adm_sec_officer_key_2026"`, and `"adm_sec_reviewer_key_2026"`, and never reads `NCU_API_KEY_ADMIN`, `NCU_API_KEY_OFFICER`, or `NCU_API_KEY_REVIEWER` from `os.environ` despite docstrings claiming environment configurability.
   - **Remediation:** Load RBAC keys exclusively from environment variables (`NCU_API_KEY_ADMIN`, `NCU_API_KEY_OFFICER`, `NCU_API_KEY_REVIEWER`), with no production admin keys hardcoded in source.

3. **[CRITICAL] Active API Key in Local `.env` & Missing `.dockerignore`**
   - **Finding:** `Admission/.env` holds a populated `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.5-flash-lite`. While `.gitignore` excludes `.env`, there is **no `.dockerignore`** file, meaning `Dockerfile`'s `COPY . /app` would copy `.env`, `backups/` (59.5 MB), `scratch/`, `logs/`, `venv/`, and `frontend/node_modules/` directly into any built container image.
   - **Remediation:** Add a strict `.dockerignore` excluding `.env`, `.env.*`, `venv/`, `node_modules/`, `backups/`, `scratch/`, `logs/`, `data/backups/`, and raw PDFs. Rotate the local `GEMINI_API_KEY` if ever exposed outside the local workstation. Create a complete `.env.example`.

4. **[HIGH] Overly Permissive CORS & Unconditional HSTS (`src/security/headers.py`)**
   - **Finding:** `Access-Control-Allow-Origin: *` is set globally alongside `script-src 'self' 'unsafe-inline'` in CSP, and `Strict-Transport-Security` is injected even over plain HTTP local development.
   - **Remediation:** Make `CORS_ALLOWED_ORIGINS` configurable via environment variable (defaulting to same-origin / localhost dev origins) and document production TLS termination via `nginx/ncu_admission.conf`.

---

### 2. RAG Pipeline & Grounding Bugs (HIGH / MEDIUM)

5. **[HIGH] Citation Validator Hallucination Bypass (`scripts/task5/citation_validator.py`)**
   - **Finding:**
     - Line 51: `chunk_pattern = re.compile(r"\b([A-Za-z0-9]+_[A-Za-z0-9_]+_P\d+_[0-9A-Za-z_]+)\b")` only matches chunk IDs containing `_P\d+_`. Fabricated chunk IDs such as `[chunk_fake_9999]` do not match and pass validation undetected.
     - Line 55: `source_pattern = re.compile(r"\b(source_policy_[a-zA-Z0-9_\-]+\.(?:txt|pdf))\b", re.IGNORECASE)` only matches filenames starting with `source_policy_`. Fabricated sources such as `[Source: fabricated_brochure_2026.pdf]` bypass validation completely.
   - **Observed Impact:** Directly caused `test_hallucinated_chunk_rejection` and `test_hallucinated_source_file_rejection` in `tests/task5/test_citations.py` to FAIL.
   - **Remediation:** Broaden `chunk_pattern` to detect bracketed/explicit chunk IDs (`chunk_[A-Za-z0-9_]+`, `CHK_...`, `TAB_...`, `PAR_...`) and `source_pattern` to detect any `.txt`/`.pdf` filenames or `[Source: ...]` references, ensuring any unrecognized chunk ID or unapproved source file triggers rejection.

6. **[HIGH] `AnswerGenerator(retrieval_pipeline=None)` Ignores Explicit `None` & Causes Qdrant File Lock Collisions (`scripts/task5/answer_generator.py`)**
   - **Finding:** Passing `retrieval_pipeline=None` explicitly (used by unit tests and offline mode) still enters the `if retrieval_pipeline is None:` branch, loading the 2 GB `BAAI/bge-m3` model and opening a second `QdrantClient(path=...)`. Because local Qdrant uses `portalocker` exclusive file locks on `.lock`, creating two instances in one process raises `portalocker.exceptions.AlreadyLocked: [Errno 13] Permission denied`.
   - **Observed Impact:** Caused 10m45s runtime and `ERROR` in `test_grounding_and_abstention.py` and `test_response_synthesis.py`.
   - **Remediation:** Distinguish omitted argument (`_UNSET = object()`) from explicit `retrieval_pipeline=None`, so explicit `None` stays lightweight and lock-free while `AnswerGenerator()` with no arguments still auto-initializes production retrieval. Also share/reuse a singleton retrieval adapter in `src/api/service.py`.

7. **[MEDIUM] Legacy Phantom Conflict Strings in `MockLLMProvider` (`scripts/task5/llm_provider.py`)**
   - **Finding:** Although Task 6.2 purged legacy conflicts (`ConflictDetector.detect_conflicts` returns `[]` and non-policy fee files were removed), `MockLLMProvider._generate_context_aware_mock` (lines 189–195, 251, 255, 301, 309) still returns hardcoded strings quoting obsolete fee numbers (`₹2,95,000`, `₹3,50,000`, `₹1,90,000`) and fake conflicts.
   - **Remediation:** Align `MockLLMProvider` responses with the 4 authoritative 2026–27 admission policy documents.

8. **[MEDIUM] Unused `Task 9` Pipeline (`scripts/task9/`)**
   - **Finding:** `scripts/task9/deep_answer_synthesizer.py` implements completeness checking and single-pass answer repair, and references a deleted `data/task8/ground_truth_130.json` path in `evidence_coverage_evaluator.py`, while `src/api/service.py` exclusively uses `scripts/task5/answer_generator.py`.
   - **Remediation:** Document `scripts/task9/` accurately as an experimental/benchmark synthesis module rather than claiming it powers the live Flask API.

---

### 3. Frontend & Backend Data Integrity Bugs (HIGH)

9. **[HIGH] Scrambled & Obsolete Fee Data in Frontend (`frontend/src/pages/Fees.tsx` & `Programmes.tsx`)**
   - **Finding:**
     - `Fees.tsx` hardcodes `AUTHORITATIVE_FEES` with mismatched values and phantom `previous` conflict columns:
       - `BBA`: listed as `₹1,90,500` (actual SOM Policy Table 14.1 fee is **₹2,41,000**; `₹1,90,500` is MTech/MCA!).
       - `MBA`: listed as `₹3,50,000` (actual SOB Policy Table 14.1 fee is **₹4,64,000**).
       - `BTech Mechanical`: listed as `₹4,64,000` (incorrectly copied from MBA).
       - `BA (Hons) Psychology`: listed as `₹1,75,000` (actual SOM Policy Table 14.1 fee is **₹1,25,000**; `₹1,75,000` is 3-Year LL.B!).
       - `BTech CSE` shows `previous: 295000` despite Task 6.2 removing all legacy pre-policy fees.
     - `Programmes.tsx` (`DEFAULT_PROGRAMMES`) contains similar stale fallback values and `has_conflict: true` flags, whereas `/api/v1/conflicts` returns `0` conflicts and `/api/v1/programmes` returns the corrected 2026–27 figures.
   - **Remediation:** Update `Fees.tsx` and `Programmes.tsx` to match the verified 4 approved admission policy documents and fetch live `/api/v1/programmes` data when available, then rebuild `src/static/`.

10. **[HIGH] Backend Route & Input Validation Gaps (`src/api/app.py`, `src/api/service.py`)**
    - **Finding:**
      - `/api/v1/feedback` opens `reports/task7_5/user_feedback.jsonl` without creating parent directories (`FileNotFoundError` if missing).
      - `top_k = int(data.get("top_k", 5))` in `/api/v1/query` throws an unhandled `ValueError` (HTTP 500) on non-numeric input and allows unbounded values.
      - `/api/v1/programmes` loads `data/generation/authoritative_resolutions.json` (which no longer exists) into an unused `fee_res` variable and returns a hardcoded list of 8 programmes.
      - `AdmissionApiService._sessions` and `_latencies` and `SlidingWindowRateLimiter._history` have no size/TTL bounds (unbounded memory growth).
      - `src/reliability/circuit_breaker.py` is implemented and tested nowhere in live API paths.
    - **Remediation:** Add `mkdir(parents=True, exist_ok=True)` in `/api/v1/feedback`, validate/clamp `top_k` (`1 <= top_k <= 20`), remove dead `fee_res` code, add bounded latency history (`deque(maxlen=1000)`) and session eviction, and add rate-limiter env var support + bucket pruning.

---

### 4. Repository Clutter, Dependencies & Testing (HIGH / MEDIUM)

11. **[HIGH] Decayed Test Suite & Missing Test Dependencies**
    - **Observed Baseline Execution (2026-12-07):**
      - `tests/task5/` (selected 7 files): **37 passed, 5 failed, 2 errors** (10m45s due to Qdrant lock & BGE-M3 reload).
      - `tests/task9/`, `tests/test_preprocessing.py`, `tests/test_html_and_tables.py`, `tests/test_pdf_and_ocr.py`, `tests/test_checkpoint_and_resume.py`, `tests/test_cli_commands.py`, `tests/test_dedup_and_years.py`, `tests/test_task2_*.py`, `tests/task4/test_task4_retrieval.py` (`-m "not integration"`): **120 passed, 5 failed, 10 errors, 1 skipped, 12 deselected**.
      - Root causes of failures/errors:
        1. `tests/task2_*` and `tests/task4/` reference `data/chunked_v1/`, `data/embeddings_v1/`, `data/processed/` deleted during the Nov 18 Data Reset.
        2. `tests/task9/test_deep_synthesis.py` instantiates decommissioned `MockRetrievalPipeline()` (raises `RuntimeError`).
        3. `tests/task5/` assertions expect pre-Task-6.2 phantom `2,95,000` conflicts and `CitationValidator` fails on regex bugs.
        4. `frontend/package.json` defines `"test": "vitest run"`, but `vitest` is not installed and zero frontend test files exist.

12. **[HIGH] Broken Local `venv` & Incomplete `requirements.txt`**
    - **Finding:** `Admission/venv/pyvenv.cfg` points to `C:\Users\Ashna\AppData\Local\Programs\Python\Python312\python.exe`, which does not exist on this workstation. `requirements.txt` omits packages imported by `ingestion/` (`requests`, `beautifulsoup4`, `Pillow`, `pydantic`, `PyMuPDF`, `pytesseract`, `playwright`) and production WSGI (`waitress`).

13. **[HIGH] Heavy Artifacts, Temp Files & Report Contradictions**
    - **Finding:**
      - `backups/` consumes **59.53 MB** (437 files); `data/ncu_raw/admission_policies/sources/SOM-Policy.pdf` is **52.18 MB**; `scratch/` has 76 ad-hoc scripts/logs; root contains `eligibility - Shortcut.lnk`, `prompt.md` (31 KB), `task7_5_prompt.txt`, `q01_prompt_debug.txt`, `*.bak` files, and ~65 `TASK*.md` reports.
      - `TASK5_FINAL_REPORT.md` cites Hybrid R@5 = `92.2%`, MRR = `0.904`, Latency = `~20.9 ms`, while `TASK5_RETRIEVAL_BENCHMARK_REPORT.md` cites Hybrid R@5 = `96.9%`, MRR = `0.941`, Latency = `13.64 ms`.
      - `TASK6_3_REAL_LLM_ANSWER_QUALITY_REPORT.md` labels the evaluation `ACCEPTED — PRODUCTION READY` despite **7/25 (28.0%) passing** (`0/5` on `DOCUMENTS`, `0/5` on `MULTI_PART`, mean score `0.543/1.000`, with Q19–Q25 hitting Gemini free-tier `429` rate limits in `data/task631_checkpoint.json`).
      - Existing `README.md` only documents `ingestion/` and omits the entire RAG pipeline, backend, frontend, and evaluation.

---

## Summary of Corrective Actions Applied in This Makeover

1. **Security & Config:** Removed hardcoded admin keys from `LoginModal.tsx` and `rbac.py` (env-driven RBAC), added `.dockerignore`, added complete `.env.example`, updated `.gitignore` to exclude backups/scratch/venv/large PDFs/local `.env`.
2. **Backend & RAG Fixes:** Fixed `CitationValidator` regexes, fixed `AnswerGenerator(retrieval_pipeline=None)` sentinel handling, fixed `/api/v1/feedback` directory creation, added `top_k` bounds validation, bounded memory structures in `AdmissionApiService` and `SlidingWindowRateLimiter`, aligned `MockLLMProvider` with 2026–27 policies, and wired `CircuitBreaker` cleanly around LLM provider calls.
3. **Frontend Fixes & Rebuild:** Fixed scrambled fees and removed phantom `2,95,000` conflict data in `Fees.tsx` and `Programmes.tsx`, rebuilt `frontend/` to `src/static/`.
4. **Repository Hygiene:** Removed temporary Windows shortcuts/prompt dumps/`*.bak` clutter, archived legacy `TASK*.md` milestone reports under `reports/archive/`, updated `requirements.txt`.
5. **Testing, CI & Documentation:** Repaired drifted tests, added comprehensive API/security/RAG unit tests, configured GitHub Actions CI, wrote `README.md` and `docs/*.md` with verified Mermaid diagrams, generated project banner and genuine app screenshots.
