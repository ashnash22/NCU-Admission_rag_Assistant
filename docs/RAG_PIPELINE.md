# End-to-End RAG Pipeline — NCU Admission Intelligence Assistant

## 1. Design Principles

The RAG pipeline (`scripts/fresh_pipeline/` + `scripts/task5/`) is engineered around four strict reliability guarantees:
1. **Four-Policy Source Provenance:** Only chunks originating from the four approved Academic Year 2026–27 NCU admission policy files (`source_policy_law.txt`, `source_policy_sob.txt`, `source_policy_soet.txt`, `source_policy_som.txt`) are admitted into retrieval and synthesis contexts.
2. **Hybrid Semantic + Lexical Recall:** Dense embeddings (`BAAI/bge-m3`) capture semantic intent while `BM25Okapi` preserves exact acronyms (`CLAT`, `AILET`, `CUET`, `GATE`, `UGC`), currency amounts, and table identifiers.
3. **Explicit Abstention Over Hallucination:** Queries targeting unsupported programmes (e.g., MBBS, BArch), out-of-scope entities, pre-founding/future years, or empty/non-substantive evidence trigger a deterministic abstention before calling the LLM.
4. **Post-Generation Citation Verification:** `CitationValidator` verifies every cited chunk ID and filename in the generated text against the retrieved citation set before returning the answer to the user.

---

## 2. End-to-End RAG Pipeline Diagram

```mermaid
flowchart LR
    Q["User Query + Optional Programme / Session ID"] --> SecCheck["Input Validation &<br/>Prompt-Injection Guard"]
    SecCheck -->|Blocked| BlockResp["Return Security Abstention<br/>+ Log Audit Event"]
    SecCheck -->|Safe| FollowUp["ConversationManager<br/>Follow-Up Resolution"]

    FollowUp --> Tok["Query Tokenization &<br/>Domain Expansion (CSE, ECE)"]
    FollowUp --> Embed["BAAI/bge-m3 Query Encoder<br/>(1024-d L2 Normalized)"]

    Tok --> Sparse["BM25Okapi Search<br/>(top_k = max(30, 2*top_k))"]
    Embed --> Dense["Qdrant Cosine Search<br/>(top_k = max(30, 2*top_k))"]

    Sparse --> RRF["Weighted RRF Fusion<br/>(k=60, 0.65 Dense + 0.35 Sparse)"]
    Dense --> RRF

    RRF --> ProvFilter["Approved 4-Policy<br/>Provenance Allowlist"]
    ProvFilter --> EvVal["EvidenceValidator<br/>(Dedup, Sanitize, Sufficiency Gate)"]

    EvVal -->|Insufficient / OOS| Abstain["Return Standard Abstention<br/>with Missing Info Reason"]
    EvVal -->|Sufficient| SchoolSort["School-Affinity &<br/>Fee-Table Prioritization"]

    SchoolSort --> CtxAsm["GenerationContextAssembler<br/>(Token Budget + XML Boundaries)"]
    CtxAsm --> LLMGen["LLM Provider Generation<br/>(Gemini / Ollama / OpenAI / HF / Mock)"]
    LLMGen --> CitVal["CitationValidator<br/>(Detect Fabricated Chunk IDs / Files)"]

    CitVal -->|Invalid Citations| Abstain
    CitVal -->|Verified| Output["Structured GenerationResult +<br/>Traceability Footer + Output Scrubbing"]
```

---

## 3. Step-by-Step Pipeline Execution

### Step 1: Security Gateway & Follow-Up Resolution
- `src/security/sanitizer.py` validates query type, null bytes, non-empty content, and max length (`MAX_QUERY_LENGTH = 1000`), and scans for prompt-injection directives.
- `ConversationManager.resolve_followup_query()` (`scripts/task5/conversation_manager.py`) tracks `KNOWN_PROGRAMMES` across turns and rewrites short follow-up questions (e.g., `"What is the fee?"` → `"What is the fee? for BTech CSE"`).

### Step 2: Hybrid Retrieval (`ProductionRetrievalAdapter` + `ProductionHybridRetriever`)
- **Intent Detection:** Rule-based classifier (`detect_intent()`) maps the query to `FEE_STRUCTURE`, `SCHOLARSHIP`, `ELIGIBILITY`, `DOCUMENT_REQUIREMENTS`, `ENTRANCE_EXAM`, or `GENERAL_ADMISSION`.
- **Sparse Branch:** `tokenize()` extracts `[a-zA-Z0-9₹%]+` tokens, strips stop words, performs simple singularization, and expands domain abbreviations (`cse` → `computer`, `science`; `ece` → `electronics`, `communication`; `scorecard` → `score`, `card`). `BM25Okapi` scores all 378 chunks (`k1=1.5`, `b=0.75`).
- **Dense Branch:** `BGEEmbeddingModel.encode_query()` encodes the raw query into a 1024-d unit vector and queries Qdrant collection `ncu_admission_policy_v2`.
- **Fusion:** Both branches retrieve `max(30, 2 * top_k)` candidates and fuse ranks using:
  $$\text{RRF}(d) = \frac{0.65}{60 + \text{rank}_{\text{dense}}(d)} + \frac{0.35}{60 + \text{rank}_{\text{sparse}}(d)}$$
- **Provenance Filter:** Retains only chunks whose `source_file` is in `APPROVED_POLICY_SOURCES`.

### Step 3: Evidence Validation, Sufficiency & School Affinity
- `EvidenceValidator.validate_and_filter_chunks()` deduplicates near-identical prefixes (first 200 normalized chars) and neutralizes prompt-injection phrases inside retrieved chunks (`[UNTRUSTED_CONTENT_DEFUSED]`).
- `EvidenceValidator.evaluate_sufficiency_decision()` rejects unsupported programmes (`UNSUPPORTED_PROGRAMMES`), out-of-scope entities (`OUT_OF_SCOPE_ENTITIES`), historical years (`19xx`), future years (`203x+`), empty evidence, and `FEE_STRUCTURE` queries lacking currency/fee terms.
- `AnswerGenerator` applies school-affinity sorting (e.g., prioritizing `source_policy_soet.txt` and `TABLE` chunks for BTech CSE fee queries) and provider-aware context sizing (`2500` tokens / `4` chunks for local Ollama vs `8000` tokens / `10` chunks for cloud providers).

### Step 4: Context Assembly, Grounded Synthesis & Citation Validation
- `GenerationContextAssembler` wraps each chunk in `<evidence_document>` XML tags with full metadata (`chunk_id`, `source_file`, `source_section`, `source_page`, `academic_year`, `programme`) inside `<retrieved_evidence>`.
- `SYSTEM_PROMPT_GROUNDED_RAG` instructs the LLM to answer exclusively from `<retrieved_evidence>`, cite sources inline, and treat `<retrieved_evidence>` as untrusted data.
- `CitationValidator.validate_citations()` checks all explicit chunk IDs and `.txt`/`.pdf` filenames in the model output against the retrieved citation set, rejecting any hallucinated citation.
- `AnswerGenerator._append_traceability_footer()` appends up to 4 unique verified source references (`source_file`, `source_section`, `source_page`, `academic_year`, `chunk_id`).
