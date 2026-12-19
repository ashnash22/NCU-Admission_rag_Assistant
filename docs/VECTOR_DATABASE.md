# Vector Database, Embeddings & Hybrid Retrieval (`Qdrant` + `BM25Okapi`)

## 1. Dense Embedding Specification (`BAAI/bge-m3`)

- **Model:** `BAAI/bge-m3` (loaded via `FlagEmbedding` `BGEM3FlagModel` with `SentenceTransformers` fallback in `scripts/task3/embedding_model.py`).
- **Dimensions:** `1024` (`float32`).
- **Normalization:** Unit L2 normalized ($\|v\|_2 = 1.0$, verified max norm deviation `1.19e-07` in `TASK5_FINAL_REPORT.md`).
- **Artifact Location:** `data/admission_policies/embeddings/chunk_embeddings.npy` (shape `(378, 1024)`), accompanied by `embedding_manifest.json`, `embedding_metadata.json`, and `embedding_config.json`.
- **Offline Cache Behavior:** `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` are set by default so model loading uses the local HuggingFace cache without network stalls.

---

## 2. Qdrant Local Vector Store (`ncu_admission_policy_v2`)

- **Storage Path:** `data/vector_store/qdrant/` (`collection/ncu_admission_policy_v2/storage.sqlite`)
- **Collection Name:** `ncu_admission_policy_v2`
- **Distance Metric:** `Cosine`
- **Indexed Point Count:** `378` (deterministic UUIDv5 point IDs generated from `chunk_id` using namespace `NCU_NAMESPACE_UUID`)
- **Payload Indexes (`37_create_versioned_qdrant_collection.py`):**
  - `school` (`KEYWORD`)
  - `programme` (`KEYWORD`)
  - `content_type` (`KEYWORD`)
  - `topic` (`KEYWORD`)
  - `academic_year` (`KEYWORD`)
  - `source_page` (`INTEGER`)

---

## 3. Production BM25 Sparse Index (`BM25Okapi`)

- **Index Path:** `data/retrieval/production_bm25_index.json` (789.3 KB, 378 documents)
- **Parameters:** `k1 = 1.5`, `b = 0.75`
- **Tokenization (`retrieval_adapter.py` & `40_build_bm25_production_index.py`):**
  - Regex `[a-zA-Z0-9₹%]+`, lowercased, stopword-filtered.
  - Preserves domain acronyms (`clat`, `ailet`, `cat`, `xat`, `cuet`, `jee`, `gate`, `bci`, `sop`) and currency markers.
  - Simple plural-to-singular expansion and domain abbreviation expansion (`cse` → `computer`, `science`; `ece` → `electronics`, `communication`; `scorecard` → `score`, `card`).

---

## 4. Query Processing & Hybrid Retrieval Workflow Diagram

```mermaid
flowchart TB
    RawQ["Raw User Query"] --> Norm["Tokenize & Expand Domain Acronyms<br/>(BM25 Branch)"]
    RawQ --> Enc["Encode with BAAI/bge-m3<br/>(1024-d Unit Vector)"]

    Norm --> BM25["BM25Okapi Scoring<br/>(top_k = max(30, 2*top_k))"]
    Enc --> QdrantSearch["Qdrant Cosine Search<br/>(ncu_admission_policy_v2, top_k = max(30, 2*top_k))"]

    BM25 --> RRF["Weighted Reciprocal Rank Fusion<br/>(k=60, dense_weight=0.65, sparse_weight=0.35)"]
    QdrantSearch --> RRF

    RRF --> TopK["Select Top-K Candidates"]
    TopK --> Allowlist["Enforce 4-Policy Source Allowlist<br/>(SOL, SOB, SOET, SOM)"]
    Allowlist --> Assembled["Return AssembledContext<br/>(intent, normalized scores, metadata)"]
```

### Why Candidate Pool Expansion (`top_k = 30`) Matters

In earlier pre-Qdrant audits (Task 4.5), fusing only top-10 dense and top-10 sparse candidates caused dense results (`weight = 0.65`) to crowd out exact lexical matches (`weight = 0.35`) ranked just outside the dense top 10. Expanding both candidate pools to `30` (`max(30, 2 * top_k)`) before applying Weighted RRF ensures acronym-heavy policy clauses (`CLAT`, `AILET`, `Form 2`) enter the fusion window cleanly.
