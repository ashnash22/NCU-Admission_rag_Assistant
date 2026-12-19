# Changelog

All notable changes to the **NCU Admission Intelligence Assistant** are documented in this file.

## [2.1.0] - 2026-12-07

### Security
- Removed hardcoded administrator API keys and input placeholder hints from `frontend/src/pages/LoginModal.tsx`.
- Replaced hardcoded `DEFAULT_KEY_ROLE_MAP` in `src/security/rbac.py` with environment-variable-driven loading (`NCU_API_KEY_ADMIN`, `NCU_API_KEY_OFFICER`, `NCU_API_KEY_REVIEWER`).
- Added server-side `/api/v1/auth/whoami` endpoint for safe RBAC role verification.
- Added `.dockerignore` to prevent `.env`, backups, `venv/`, `node_modules/`, and raw PDFs from entering Docker images.
- Made CORS origin configurable via `CORS_ALLOWED_ORIGINS` and gated HSTS on `ENVIRONMENT=production`.

### Fixed
- Fixed `CitationValidator` regex patterns in `scripts/task5/citation_validator.py` so fabricated chunk IDs and unapproved filenames are reliably detected and rejected.
- Fixed `AnswerGenerator` sentinel handling (`_UNSET`) in `scripts/task5/answer_generator.py` so `retrieval_pipeline=None` stays lightweight and avoids Qdrant local `.lock` collisions in unit tests.
- Fixed scrambled/legacy fee schedules and phantom `2,95,000` conflict indicators in `frontend/src/pages/Fees.tsx` and `frontend/src/pages/Programmes.tsx`; rebuilt `src/static/` bundle.
- Fixed `/api/v1/feedback` directory creation (`mkdir(parents=True, exist_ok=True)`) and added strict `top_k` and `retrieval_mode` validation in `src/api/app.py`.
- Bounded session pool size and latency history in `src/api/service.py`, and added stale-key pruning plus env-var limits in `src/security/rate_limiter.py`.
- Aligned `MockLLMProvider` responses with the four approved 2026–27 admission policies.

### Documentation & Tooling
- Added `PROJECT_AUDIT.md`, full `docs/` technical documentation suite with Mermaid diagrams, professional `README.md`, SVG project banner, genuine UI screenshots, GitHub issue/PR templates, and GitHub Actions CI workflow.
- Archived 75 historical task milestone reports to `reports/archive/` and removed temporary debug/shortcut/backup clutter.

## [2.0.0] - 2026-11-24
- Integrated React 18 / TypeScript / Vite portal with Flask production API (`src/api/`), RBAC, rate limiting, and audit logging.
- Built policy-aware 378-chunk unified corpus (`data/admission_policies/chunks/all_chunks_unified.jsonl`), `BAAI/bge-m3` Qdrant collection (`ncu_admission_policy_v2`), and `BM25Okapi` sparse index with Weighted RRF.
- Added Google Gemini (`GeminiProvider`) and local Ollama (`OllamaProvider`) support.

## [1.0.0] - 2026-11-18
- Initial ingestion (`ingestion/`), preprocessing (`preprocessing/`), and controlled policy data reset.
