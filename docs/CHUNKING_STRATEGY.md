# Chunking Strategy — Policy-Aware & Dual-Layer Table Architecture

## 1. Why Fixed-Size Chunking Fails for Admission Policies

Naive fixed-character or fixed-token sliding windows break university admission rules mid-clause—separating a programme name from its tuition fee row, splitting percentage thresholds from mandatory subject combinations, or severing scholarship continuation conditions (such as minimum CGPA rules) from their eligibility slabs.

To eliminate context fragmentation, the Fresh Pipeline (`scripts/fresh_pipeline/17_configure_policy_chunking.py` through `20_build_parent_child_relationships.py`) builds a **378-chunk unified hierarchy** stored in `data/admission_policies/chunks/all_chunks_unified.jsonl`.

---

## 2. Content-Type Configuration (`chunking_config.json`)

| Content Type | Min Tokens | Target Tokens | Max Tokens | Overlap | Chunking Rule |
|---|---:|---:|---:|---:|---|
| `ELIGIBILITY` | 200 | 450 | 700 | 0 | Atomic qualification + marks + subjects + entrance tests + category reservations |
| `ADMISSION_PROCEDURE` | 150 | 380 | 550 | 40 | Chronological application, merit list, and document verification steps |
| `FEES_AND_PAYMENT` | 200 | 420 | 650 | 0 | Tuition, development, caution deposit, payment installments, escalation, bank details |
| `SCHOLARSHIP` | 200 | 450 | 700 | 0 | Scholarship slabs, waivers, best-5 rules, and 8.5 CGPA renewal conditions |
| `REFUND_AND_WITHDRAWAL` | 180 | 400 | 600 | 0 | UGC refund percentage slabs, withdrawal cutoffs, and cancellation liability |
| `GENERAL_POLICY` | 150 | 350 | 500 | 30 | Definitions, statutory recognition, laptop rules, gap-year affidavits |
| `STATUTORY_UNDERTAKING` | 180 | 400 | 650 | 0 | Student/parent declarations, anti-ragging forms, NRI certificates |
| `TABLE` | 150 | 500 | 800 | 0 | Dual-layer Markdown matrix + denormalized natural-language sentences |

---

## 3. Dual-Layer Table-Aware Chunking (`19_generate_table_aware_chunks.py`)

Every extracted policy table (55 tables across the 4 policies) is packaged as a self-contained chunk (`TAB_{DOC_ID}_T{TABLE_ID}_P{PAGE}`) containing:
1. **Contextual Header:** `[School Name - Table ID: Title | Academic Year 2026-27 | Source: Page N]`
2. **Layer 1 — Markdown Matrix:** Preserves exact row/column structure, INR figures, and footnotes.
3. **Layer 2 — Natural Language Semantic Representation:** Self-contained sentences expressing every table row with explicit entity binding (school, programme, academic year, metric) so dense embedding search (`BAAI/bge-m3`) matches tabular facts accurately.

All 55 table chunks in `chunk_completeness_summary.json` have `tables_missing_nl_count: 0` (100% dual-layer coverage).

---

## 4. Hierarchical Parent-Child Linkage (`20_build_parent_child_relationships.py`)

- **Child Chunks:** Granular policy clauses (`CHK_*`) and dual-layer table chunks (`TAB_*`) optimized for high-precision vector and BM25 matching.
- **Macro Parent Chunks (`PAR_*`, `content_type: MACRO_PARENT`):** Group related clauses and tables by `(document_id, topic)` across page ranges so downstream context assemblers can reference broader section scope.
- **Verified Totals (`data/admission_policies/chunks/chunk_completeness_summary.json`):**
  - Total unified chunks indexed: **378**
  - Empty chunks: **0**
  - Duplicate chunks: **0**
  - Total table chunks: **55** (0 missing natural-language representation)
  - Broken parent links: **0** (100% parent-child linkage)

---

## 5. 16-Field Metadata & Provenance Schema

Every chunk record carries full traceability metadata:
`chunk_id`, `document_id`, `source_file`, `source_page`, `section_title`, `section_path`, `content_type`, `topic`, `school_or_scope`, `academic_year`, `chunking_strategy`, `parent_chunk_id`, `source_record_id`, `chunk_text`, `token_count`, `char_count`.
