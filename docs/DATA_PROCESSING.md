# Data Ingestion & Preprocessing Pipeline

## 1. Overview

Data acquisition and normalization span two modular Python packages:
- **`ingestion/`:** Resumable web crawling, HTML/PDF extraction, grouped table parsing, Tesseract OCR fallback, and SQLite WAL state tracking.
- **`preprocessing/`:** Text cleaning, currency/academic-year normalization, programme alias resolution, metadata extraction, duplicate detection, and cross-document consistency auditing.

Following the controlled data reset (November 18, 2026), the active knowledge corpus is scoped exclusively to the **four approved NCU Admission Policy documents for Academic Year 2026–27** (`Law-Policy.pdf`, `SOB-Policy.pdf`, `SOET-Policy.pdf`, `SOM-Policy.pdf`) and their validated text extractions in `data/ncu_raw/admission_policies/extracted/`.

---

## 2. Document Ingestion Workflow Diagram

```mermaid
flowchart TD
    Src["Official NCU Admission Policy Sources<br/>(SOET, SOB, SOL, SOM PDFs & Pages)"] --> Disc["SourceDiscovery &<br/>CheckpointManager (SQLite WAL)"]
    Disc --> Hash{"SHA-256 Content<br/>Changed?"}
    Hash -->|Unchanged + Resume| Skip["Skip Already-Extracted Source"]
    Hash -->|New or Modified| Extract["PDFExtractor (PyMuPDF)<br/>or HTMLExtractor (BeautifulSoup)"]

    Extract --> ScanCheck{"Scanned Page<br/>(Low Text)?"}
    ScanCheck -->|Text Native| TableParse["PolicyTableParser &<br/>TableExtractor"]
    ScanCheck -->|Scanned| OCR["OCRProcessor (Tesseract)<br/>or Flag NEEDS_REVIEW"]
    OCR --> TableParse

    TableParse --> Clean["TextCleaner & TextNormalizer<br/>(NFC, Ligatures, INR, Years)"]
    Clean --> Write["Atomic OutputWriter<br/>(.txt, .jsonl, _manifest.json)"]
    Write --> Preproc["PreprocessingPipeline<br/>(Aliases, Dedup, Consistency, Quality)"]
```

---

## 3. Ingestion Package (`ingestion/`)

| Module | Purpose |
|---|---|
| `cli.py` / `run.py` | CLI orchestrator (`python -m ingestion.run --category ... --resume --validate --status`) |
| `config.py` | `PipelineConfig` (Pydantic model), timeouts, retry backoff, Tesseract & Playwright options |
| `state_store.py` | SQLite WAL persistence (`sources`, `pages`, `tables`, `records`, `checkpoints`) |
| `checkpoint_manager.py` | SHA-256 content hashing and resumable delta detection |
| `pdf_extractor.py` | PyMuPDF (`fitz`) reading-order extraction, table detection, scanned-page detection |
| `policy_table_parser.py` | Converts structured policy tables into Markdown matrices + natural-language representations |
| `table_extractor.py` | Multi-level grouped header (`colspan`/`rowspan`) cell-coordinate parser |
| `html_extractor.py` | Specialized DOM extractors for eligibility tabs, fee selectors, and scholarships |
| `browser_renderer.py` | Optional headless Playwright renderer for JS-driven pages |
| `ocr_processor.py` | Tesseract OCR wrapper with word confidence scoring and graceful `NEEDS_REVIEW` fallback |
| `output_writer.py` / `output_exporter.py` | Atomic `.tmp` write-and-rename guarantees for TXT, JSONL, and manifests |
| `validators.py` | Structural, arithmetic (`Tuition + Development = Total Annual`), and completeness validation |

---

## 4. Preprocessing & Quality Controls (`preprocessing/`)

1. **Unicode & Artifact Cleaning (`text_cleaner.py`):**
   - Applies Unicode `NFC` normalization, expands typographic ligatures (`ﬀ`, `ﬃ`, `ﬂ`), decodes HTML entities, repairs hyphenated line breaks (`appli-\ncable` → `applicable`), joins broken mid-sentence wraps, and strips isolated page numbers.
2. **Entity & Currency Normalization (`text_normalizer.py`, `course_aliases.py`, `entity_normalizer.py`):**
   - Standardizes Indian currency representations (`INR 2,62,000`, `Rs. 2,62,000/-`, `₹ 2,62,000`) and academic year ranges (`2026-27`).
   - Maps programme variants (`B.Tech CSE`, `BTech Computer Science`) to canonical programme names via `CourseAliasResolver`.
3. **Deduplication & Cross-Document Consistency (`duplicate_detector.py`, `consistency_validator.py`):**
   - Distinguishes shared institutional clauses (e.g., UGC refund guidelines appearing across school policies) from true duplicates.
   - Audits fee and entrance exam consistency across documents without silently averaging or overwriting figures.
4. **Active Extracted Policy Corpus (`data/ncu_raw/admission_policies/extracted/`):**
   - `source_policy_law.txt` (102.0 KB) — School of Law (SOL)
   - `source_policy_sob.txt` (82.6 KB) — School of Business (SOB)
   - `source_policy_soet.txt` (120.1 KB) — School of Engineering & Technology (SOET)
   - `source_policy_som.txt` (121.6 KB) — School of Management & Liberal Studies (SOM&LS)
