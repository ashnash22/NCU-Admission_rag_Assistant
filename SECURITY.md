# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **NCU Admission Intelligence Assistant** (such as credential exposure, prompt-injection bypass, RBAC escalation, or path traversal), please **do not** disclose it publicly via a GitHub issue before remediation.

Instead, contact the maintainer directly via [GitHub (@MayankNarang0605)](https://github.com/MayankNarang0605) with:
- A description of the vulnerability and affected component/file.
- Steps to reproduce or proof-of-concept request payload.
- Potential impact assessment.

## Security Controls Implemented

- **Environment-Driven Credentials:** LLM API keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`) and RBAC API keys (`NCU_API_KEY_ADMIN`, `NCU_API_KEY_OFFICER`, `NCU_API_KEY_REVIEWER`) are loaded strictly from environment variables—never hardcoded in backend or frontend source.
- **Prompt Injection Defense & XML Context Isolation:** User inputs and retrieved chunks are scanned against injection signatures (`src/security/sanitizer.py`, `scripts/task5/evidence_validator.py`), and retrieved documents are wrapped inside untrusted `<retrieved_evidence>` XML boundaries.
- **Output Scrubbing:** Responses pass through `scrub_sensitive_information()` to redact accidental filesystem paths or credential patterns.
- **Sliding-Window Rate Limiting:** Per-role request throttling (`APPLICANT`, `ADMISSIONS_OFFICER`, `ADMINISTRATOR`, `REVIEWER`) with bounded history tracking.
- **HTTP Security Headers & Payload Limits:** Flask enforces a 100 KB max request body (`MAX_CONTENT_LENGTH`) and injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Content-Security-Policy`.
- **Container & VCS Hygiene:** `.gitignore` and `.dockerignore` exclude `.env`, `.env.*`, backups, local SQLite locks, and raw source PDFs.

For a deeper technical security review, see [docs/SECURITY.md](docs/SECURITY.md).
