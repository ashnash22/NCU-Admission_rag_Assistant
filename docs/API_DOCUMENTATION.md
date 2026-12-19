# REST API Documentation — NCU Admission Intelligence Assistant

**Base URL (Local):** `http://127.0.0.1:8000`  
**Maximum Payload Size:** `100 KB` (`102,400` bytes; larger payloads return HTTP `413`)  
**Authentication (Optional for Public Endpoints, Required for Admin):** `X-API-Key: <key>` or `Authorization: Bearer <key>`

---

## 1. Endpoint Summary

| Method | Path | Auth / Permission | Description |
|---|---|---|---|
| `GET` | `/` | Public | Serves React SPA (`src/static/index.html`) |
| `GET` | `/classic` | Public | Serves legacy single-file HTML UI (`index_classic.html`) |
| `GET` | `/health` | Public (`health`) | Service uptime and subsystem operational status |
| `GET` | `/api/v1/info` | Public (`info`) | Institution metadata, supported schools, endpoint list |
| `GET` | `/api/v1/metrics` | Public | Latency percentiles (`p50`, `p95`, `p99`, `mean`) and throughput |
| `GET` | `/api/v1/auth/whoami` | Public | Resolves current RBAC role from `X-API-Key` / `Bearer` header |
| `POST` | `/api/v1/query` | `query` | Stateless grounded admission query |
| `POST` | `/api/v1/conversation` | `conversation` | Stateful multi-turn conversation turn with session locking |
| `POST` | `/api/v1/session/reset` | `session_reset` | Clears conversation history and frees session memory |
| `GET` | `/api/v1/programmes` | Public | Structured programme, fee, eligibility, and intake catalogue |
| `GET` | `/api/v1/conflicts` | Public | Institutional conflict register (`0` active conflicts across 4 approved policies) |
| `POST` | `/api/v1/feedback` | Public | Appends user rating/comment to `reports/task7_5/user_feedback.jsonl` |
| `GET` | `/api/v1/admin/audit` | `admin_audit` (`ADMINISTRATOR` only) | Returns latest 50 security audit events |

---

## 2. Endpoint Details & Examples

### `GET /health`
Returns runtime status and subsystem readiness.
```json
{
  "status": "HEALTHY",
  "service": "NCU Admission Intelligence Assistant API",
  "version": "2.0.0-production",
  "uptime_seconds": 51.57,
  "active_sessions_count": 0,
  "subsystems": {
    "task1_data_normalization": "OPERATIONAL",
    "task2_chunk_store": "OPERATIONAL",
    "task3_vector_store": "OPERATIONAL (Read-Only)",
    "task4_retrieval_engine": "OPERATIONAL",
    "task5_grounded_synthesis": "OPERATIONAL",
    "task7_security_gateway": "OPERATIONAL (RBAC, Rate Limiting & Audit)"
  }
}
```

### `POST /api/v1/query`
Stateless single-turn grounded query.

**Request:**
```json
{
  "query": "What is the annual tuition fee for BTech CSE?",
  "programme": "BTech CSE",
  "top_k": 5,
  "retrieval_mode": "hybrid"
}
```
- `query` *(string, required, max 1000 chars)*
- `programme` *(string, optional)*
- `top_k` *(integer, optional, default `5`, clamped `1..20`)*
- `retrieval_mode` *(string, optional: `"hybrid"` | `"dense"` | `"sparse"`, default `"hybrid"`)*

**Response (`200 OK`):**
```json
{
  "query": "What is the annual tuition fee for BTech CSE?",
  "answer": "According to the SOET Admission Policy (source_policy_soet.txt, Table 15.1)...",
  "category": "FEE_STRUCTURE",
  "citations": [
    {
      "source_file": "source_policy_soet.txt",
      "section": "Table 15.1: School of Engineering & Technology Annual Fee Structure (Academic Year 2026-27, in INR)",
      "page": 13,
      "academic_year": "2026-27",
      "chunk_id": "TAB_SOET_POLICY_2026_T15_1_P13",
      "programme": "School of Engineering & Technology (SOET)",
      "snippet": "..."
    }
  ],
  "conflicts": [],
  "abstained": false,
  "abstention_reason": null,
  "grounding_score": 1.0,
  "latency_ms": 2848.8,
  "model_used": "gemini-2.5-flash",
  "provider_used": "GeminiProvider"
}
```

### `POST /api/v1/conversation`
Stateful multi-turn dialog turn with per-session non-blocking lock.

**Request:**
```json
{
  "session_id": "session-abc123",
  "message": "What about scholarships for it?",
  "programme": null
}
```
- Returns all `/api/v1/query` fields plus `session_id`, `active_programme`, and `turn_count`.
- Concurrent requests to the same `session_id` return an immediate `abstained: true` response with `abstention_reason: "CONCURRENT_REQUEST_REJECTED"`.

### `POST /api/v1/session/reset`
**Request:** `{"session_id": "session-abc123"}`  
**Response:** `{"status": "RESET_SUCCESS", "session_id": "session-abc123"}` (or `"SESSION_NOT_FOUND"`).

### `GET /api/v1/admin/audit`
Requires `X-API-Key` matching `NCU_API_KEY_ADMIN`. Returns `403 Forbidden` for `APPLICANT`, `ADMISSIONS_OFFICER`, and `REVIEWER`.

---

## 3. Error Codes

| HTTP Status | Meaning | Common Causes |
|---:|---|---|
| `400` | Bad Request | Empty `query`/`message`/`session_id`, query `> 1000` chars, null byte, invalid `top_k` or `retrieval_mode` |
| `403` | Forbidden | Calling `/api/v1/admin/audit` without `ADMINISTRATOR` API key |
| `413` | Payload Too Large | Request body exceeds `100 KB` |
| `429` | Too Many Requests | Role sliding-window rate limit exceeded (`retry_after_seconds: 60`) |
| `500` | Internal Server Error | Unhandled backend/LLM failure |
