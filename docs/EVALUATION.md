# Evaluation & Quality Benchmarks

> [!NOTE]
> All metrics below are taken directly from recorded benchmark artifacts and actual test runs in this repository. Where earlier reports conflicted or hit external API rate limits, both sets of numbers are reported transparently.

---

## 1. Answer Generation Workflow Diagram

```mermaid
flowchart TD
    Chunks["Validated & School-Sorted Evidence Chunks"] --> Budget{"Provider Context<br/>Budget"}
    Budget -->|Cloud: Gemini / OpenAI| CloudCtx["Up to 10 Chunks / 8,000 Tokens"]
    Budget -->|Local CPU: Ollama| LocalCtx["Up to 4 Chunks / 2,500 Tokens"]

    CloudCtx --> Prompt["Build XML-Bounded Prompt<br/>(History + Evidence + Category Rules)"]
    LocalCtx --> Prompt

    Prompt --> Synth["LLM Provider Synthesis<br/>(temp = 0.1)"]
    Synth -->|LLMError / Timeout / 429| ErrAbstain["Return Service Error Abstention<br/>(Zero Mock Fallback)"]
    Synth -->|Success| CitCheck["CitationValidator<br/>Verify Chunk IDs & Source Files"]

    CitCheck -->|Fabricated Citation| Reject["Reject Answer & Abstain"]
    CitCheck -->|Verified| Extract["Extract Structured Fee/Eligibility Payload<br/>+ Append Verified Sources Footer"]
```

---

## 2. Retrieval Evaluation Results (378 Canonical Chunks)

### A. 64-Question Production Retrieval Benchmark (`TASK5_RETRIEVAL_BENCHMARK_REPORT.md`)

Evaluated across 64 questions spanning Fees (16), Eligibility (16), Scholarships (16), and Documents (16) against `ncu_admission_policy_v2` (Qdrant) and `production_bm25_index.json`:

| Modality | Recall@5 | Recall@10 | MRR | Precision@5 | Mean Latency |
|---|---:|---:|---:|---:|---:|
| **Dense (`BAAI/bge-m3` via Qdrant)** | 92.2% | 93.8% | 0.849 | 75.0% | 12.77 ms |
| **Sparse (`BM25Okapi`)** | 96.9% | 96.9% | 0.958 | 85.0% | 0.79 ms |
| **Hybrid RRF (0.65 Dense + 0.35 Sparse, k=60)** | **96.9%** | **96.9%** | **0.941** | **85.3%** | **13.64 ms** |

**Hybrid RRF Category Breakdown (`TASK5_RETRIEVAL_BENCHMARK_REPORT.md`):**
- **Fee Policies (16 Q):** Recall@5 `93.8%`, Recall@10 `93.8%`, MRR `0.906`, Precision@5 `87.5%`
- **Eligibility Policies (16 Q):** Recall@5 `93.8%`, Recall@10 `93.8%`, MRR `0.891`, Precision@5 `77.5%`
- **Scholarship Policies (16 Q):** Recall@5 `100.0%`, Recall@10 `100.0%`, MRR `1.000`, Precision@5 `93.8%`
- **Document Policies (16 Q):** Recall@5 `100.0%`, Recall@10 `100.0%`, MRR `0.969`, Precision@5 `82.5%`

*(Note: `TASK5_FINAL_REPORT.md` records an earlier/stricter multi-keyword run on the same 64 questions with Hybrid R@5 `92.2%`, R@10 `93.8%`, MRR `0.904`, mean latency `~20.9 ms`: ~6.3 ms Qdrant + ~14.5 ms BM25 + ~0.1 ms RRF.)*

### B. 25-Question Task 6 Retrieval Check (`data/retrieval_test_25_results.json`)
- **Top-10 Evidence Retrieval Rate:** `25 / 25` (`100.0%`)
- **Top-5 Evidence Retrieval Rate:** `23 / 25` (`92.0%`)
- **Top-1 Evidence Retrieval Rate:** `14 / 25` (`56.0%`)

---

## 3. End-to-End Real LLM Evaluation Results

### A. Google Gemini (`gemini-2.5-flash`) — 25 Questions (`data/real_llm_eval_25_results.json` & `data/task631_checkpoint.json`)
- **Initial Run (`TASK6_3_REAL_LLM_ANSWER_QUALITY_REPORT.md`):**
  - **PASS (`>= 0.70`):** `7 / 25` (`28.0%`) — Fees `4/5`, Scholarships `2/5`, Eligibility `1/5`, Documents `0/5`, Multi-Part `0/5`
  - **PARTIAL (`0.40–0.69`):** `10 / 25`
  - **FAIL (`< 0.40`):** `8 / 25`
  - **Mean Score:** `0.543 / 1.000`
  - **Root Cause Audit (`data/task631_checkpoint.json`):** Questions 19–24 (Documents Q19–Q20 and Multi-Part Q21–Q24) failed due to **Gemini free-tier `429` rate-limit exhaustion** (`RATE_LIMITED`), which the system safely converted into service-error abstentions rather than falling back to `MockLLMProvider`. Across the 18 non-rate-limited questions, `7` passed, `10` scored partial, and `1` failed (`Q12`). Legacy `₹2,95,000` leakage was `0`.

### B. Local Ollama (`llama3.2:3b`, CPU-Only 4-Core / 7.77 GB RAM) (`data/task6_4_2_checkpoint.json`)
- After fixing the context budget (`2500` tokens / `4` chunks) and off-by-one retry bug in Task 6.4.1, **Q01 (B.Tech CSE fee breakdown)** passed with score **`1.0`** (`Tuition ₹2,62,000`, `Dev ₹65,500`, `Total ₹3,27,500`, NRI `₹4,68,000`), grounded in `CHK_SOET_POLICY_2026_P13_036`.
- **Measured CPU Latency on Q01:** `173.31 seconds` (`1906` approx. prompt tokens) due to CPU-only token evaluation speed (~10–15 tok/s). Full 25-question batch inference was not completed on CPU hardware due to per-query latency.
