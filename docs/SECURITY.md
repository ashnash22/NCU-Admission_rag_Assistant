# Security Architecture & Hardening

## 1. Threat Model & Defenses

| Threat Vector | Mitigation Implemented | Location |
|---|---|---|
| **Direct Prompt Injection** | Regex-based signature filtering in API gateway + `EvidenceValidator` | `src/security/sanitizer.py`, `scripts/task5/evidence_validator.py` |
| **Indirect Prompt Injection (via Documents)** | `sanitize_text()` defuses instructions (`[UNTRUSTED_CONTENT_DEFUSED]`) and wraps chunks in `<retrieved_evidence>` XML tags | `scripts/task5/evidence_validator.py`, `scripts/task5/context_assembler.py` |
| **Citation Hallucination** | `CitationValidator` verifies every cited chunk ID and filename against the retrieved citation set | `scripts/task5/citation_validator.py` |
| **Credential / Path Leakage** | `scrub_sensitive_information()` redacts Windows/Unix paths, `sk-...`, `adm_sec_...`, and `api_key=...` patterns | `src/security/sanitizer.py` |
| **Unauthorized Admin Access** | RBAC `@require_permission` enforces `ADMINISTRATOR` role on `/api/v1/admin/audit` using env-loaded keys | `src/security/rbac.py` |
| **API Abuse / DoS** | 100 KB `MAX_CONTENT_LENGTH`, `MAX_QUERY_LENGTH = 1000`, `top_k` clamped `1..20`, sliding-window rate limiter | `src/api/app.py`, `src/security/rate_limiter.py` |
| **Clickjacking / MIME Sniffing / XSS** | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, CSP, `Referrer-Policy`, `Permissions-Policy` | `src/security/headers.py`, `nginx/ncu_admission.conf` |
| **Secret Exposure in VCS / Docker** | `.gitignore` & `.dockerignore` exclude `.env`, `.env.*`, backups, logs, and raw PDFs | `.gitignore`, `.dockerignore` |

---

## 2. Role-Based Access Control (RBAC)

Keys are loaded dynamically from environment variables (comma-separated values supported):
- `NCU_API_KEY_ADMIN` → `administrator` (`query`, `conversation`, `session_reset`, `admin_audit`, `health`, `info`)
- `NCU_API_KEY_OFFICER` → `admissions_officer` (`query`, `conversation`, `session_reset`, `health`, `info`)
- `NCU_API_KEY_REVIEWER` → `reviewer` (`health`, `info`)
- Unauthenticated requests default to `applicant` (`query`, `conversation`, `session_reset`, `health`, `info`).

Keys are transmitted via `X-API-Key` or `Authorization: Bearer <key>` and verified server-side via `GET /api/v1/auth/whoami`. No credentials are stored in frontend source code.

---

## 3. Rate Limiting

Sliding-window 60-second rate limiting (`src/security/rate_limiter.py`) is configurable via environment variables:
- `RATE_LIMIT_APPLICANT` (default `60` req/min)
- `RATE_LIMIT_OFFICER` (default `300` req/min)
- `RATE_LIMIT_ADMIN` (default `1000` req/min)
- `RATE_LIMIT_REVIEWER` (default `120` req/min)

Expired IP/key buckets are pruned automatically once tracked keys exceed `10,000` to prevent unbounded memory growth.

---

## 4. Audit Logging

Security events (`RATE_LIMIT_EXCEEDED`, `PAYLOAD_TOO_LARGE`, `PROMPT_INJECTION_BLOCKED`) are logged as structured JSON lines to `reports/task7/security_audit.jsonl` via `log_security_event()` and exposed to administrators at `GET /api/v1/admin/audit`.
