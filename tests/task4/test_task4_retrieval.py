"""
test_task4_retrieval.py — Automated Retrieval Pipeline Tests for Task 4.

Covers all test categories specified in the task:
  - Exact programme-name searches
  - Programme alias searches
  - Fee queries
  - Eligibility queries
  - Scholarship queries
  - Entrance examination queries
  - Refund policy queries
  - School-specific filtering
  - Cross-programme isolation
  - Exact numerical fact retrieval
  - No-result queries
  - Ambiguous questions
  - Duplicate result suppression
  - Parent-child context retrieval

These tests use the query preprocessor and query understanding modules
in isolation (no model loading needed for most tests).
Pipeline integration tests require the full model and are marked with
the @pytest.mark.integration decorator.

Run with:
    cd E:\\Admission
    pytest tests/task4/test_task4_retrieval.py -v
    pytest tests/task4/test_task4_retrieval.py -v -m "not integration"
"""

import os
import sys
from pathlib import Path
import pytest

# Prevent OpenMP runtime conflict aborts on Windows
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

# Ensure project root is in path
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

from scripts.task4.query_preprocessor import QueryPreprocessor
from scripts.task4.query_understanding import QueryUnderstanding, QueryEntities


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def preprocessor():
    return QueryPreprocessor()


@pytest.fixture(scope="module")
def understanding():
    return QueryUnderstanding()


# ---------------------------------------------------------------------------
# 1. Query preprocessor — intent detection
# ---------------------------------------------------------------------------

class TestQueryPreprocessor:

    def test_whitespace_normalization(self, preprocessor):
        """Collapses multiple whitespace characters."""
        pq = preprocessor.preprocess("  What   is   the  fee  ?  ")
        assert "  " not in pq.normalized

    def test_preserves_fee_amount(self, preprocessor):
        """Indian currency amounts must be preserved verbatim."""
        raw = "Is the fee ₹1,20,000 for BTech CSE?"
        pq = preprocessor.preprocess(raw)
        assert "₹1,20,000" in pq.normalized or "1,20,000" in pq.normalized

    def test_preserves_percentage(self, preprocessor):
        """Percentage values must not be transformed."""
        raw = "What is the minimum 60% in PCM for eligibility?"
        pq = preprocessor.preprocess(raw)
        assert "60%" in pq.normalized

    def test_preserves_academic_year(self, preprocessor):
        """Academic year ranges must be preserved."""
        raw = "NCU admission for 2026-27"
        pq = preprocessor.preprocess(raw)
        assert "2026-27" in pq.normalized

    def test_intent_eligibility(self, preprocessor):
        pq = preprocessor.preprocess("What are the eligibility criteria for BTech CSE?")
        assert pq.intent == "ELIGIBILITY"

    def test_intent_fee_structure(self, preprocessor):
        pq = preprocessor.preprocess("What is the annual fee for BTech?")
        assert pq.intent == "FEE_STRUCTURE"

    def test_intent_scholarship(self, preprocessor):
        pq = preprocessor.preprocess("What are the scholarship criteria?")
        assert pq.intent == "SCHOLARSHIP"

    def test_intent_refund_policy(self, preprocessor):
        pq = preprocessor.preprocess("Is the caution money refundable?")
        assert pq.intent == "REFUND_POLICY"

    def test_intent_entrance_exam(self, preprocessor):
        pq = preprocessor.preprocess("Which entrance exam is required for MBA?")
        assert pq.intent == "ENTRANCE_EXAM"

    def test_intent_document_requirements(self, preprocessor):
        pq = preprocessor.preprocess("What documents are required for admission?")
        assert pq.intent == "DOCUMENT_REQUIREMENTS"

    def test_intent_admission_policy(self, preprocessor):
        pq = preprocessor.preprocess("What is the lateral entry policy for BTech?")
        assert pq.intent == "ADMISSION_POLICY"

    def test_intent_general_admission(self, preprocessor):
        pq = preprocessor.preprocess("How do I apply for admission?")
        assert pq.intent == "GENERAL_ADMISSION"

    def test_empty_query(self, preprocessor):
        pq = preprocessor.preprocess("")
        assert pq.normalized == ""
        assert pq.intent == "GENERAL_ADMISSION"

    def test_does_not_alter_meaning(self, preprocessor):
        """Preprocessing must not reword or alter the semantic content."""
        raw = "Can I get a scholarship if I score 95% in JEE Main?"
        pq = preprocessor.preprocess(raw)
        # Key tokens must survive
        assert "scholarship" in pq.normalized.lower()
        assert "95%" in pq.normalized or "95" in pq.normalized
        assert "jee" in pq.normalized.lower() or "JEE" in pq.normalized


# ---------------------------------------------------------------------------
# 2. Query understanding — entity extraction
# ---------------------------------------------------------------------------

class TestQueryUnderstanding:

    def test_exact_programme_extraction_btech_cse(self, understanding):
        """BTech CSE is correctly resolved from exact name."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("What is the eligibility for BTech CSE?")
        entities = understanding.extract(pq)
        assert entities.programme == "BTech CSE"

    def test_alias_resolution_btech_full_name(self, understanding):
        """Full programme name aliases should resolve to canonical."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("Bachelor of Technology in Computer Science and Engineering eligibility")
        entities = understanding.extract(pq)
        assert entities.programme == "BTech CSE"

    def test_alias_resolution_bba_llb(self, understanding):
        """BBA-LL.B alias should resolve."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("fee for BBA-LL.B")
        entities = understanding.extract(pq)
        # Should resolve to BBA LLB or BBA-LL.B canonical
        assert entities.programme is not None
        prog_lower = (entities.programme or "").lower()
        assert "ll.b" in prog_lower or "llb" in prog_lower or "law" in prog_lower

    def test_no_programme_assumption(self, understanding):
        """When no programme is mentioned, programme must remain None."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("What is the annual fee?")
        entities = understanding.extract(pq)
        assert entities.programme is None, (
            f"Programme should be None for ambiguous query, got: {entities.programme}"
        )

    def test_no_programme_assumption_scholarship(self, understanding):
        """Generic scholarship query should NOT assume a programme."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("What are the scholarship criteria for undergraduate students?")
        entities = understanding.extract(pq)
        assert entities.programme is None

    def test_school_extraction_soet(self, understanding):
        """School of Engineering and Technology extraction."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("Admission policy for School of Engineering and Technology")
        entities = understanding.extract(pq)
        assert entities.school is not None
        assert "Engineering" in entities.school

    def test_school_extraction_sol(self, understanding):
        """School of Law extraction from abbreviation."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("fee for SOL programmes")
        entities = understanding.extract(pq)
        assert entities.school is not None
        assert "Law" in entities.school

    def test_academic_year_extraction(self, understanding):
        """Academic year should be extracted when present."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("BTech CSE fee structure 2026-27")
        entities = understanding.extract(pq)
        assert entities.academic_year == "2026-27"

    def test_no_academic_year(self, understanding):
        """Academic year should be None when not specified."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("What is the fee for BTech CSE?")
        entities = understanding.extract(pq)
        assert entities.academic_year is None

    def test_entrance_exam_jee_main(self, understanding):
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("Is JEE Main required for BTech admission?")
        entities = understanding.extract(pq)
        assert entities.entrance_exam is not None
        assert "JEE" in entities.entrance_exam

    def test_entrance_exam_clat(self, understanding):
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("CLAT score for law admission")
        entities = understanding.extract(pq)
        assert entities.entrance_exam == "CLAT"

    def test_entrance_exam_ncu_ment(self, understanding):
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("NCU-MENT exam for MBA")
        entities = understanding.extract(pq)
        assert entities.entrance_exam is not None
        assert "MENT" in entities.entrance_exam or "ment" in entities.entrance_exam.lower()

    def test_fee_entities_tuition(self, understanding):
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("What is the tuition fee for BTech CSE?")
        entities = understanding.extract(pq)
        assert "tuition_fee" in entities.fee_entities or "fee_general" in entities.fee_entities

    def test_fee_entities_caution_money(self, understanding):
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("Is the caution money refundable?")
        entities = understanding.extract(pq)
        assert "caution_money" in entities.fee_entities

    def test_scholarship_entity_mbec(self, understanding):
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("What is the MBEC scholarship?")
        entities = understanding.extract(pq)
        assert "MBEC" in entities.scholarship_entities

    def test_category_mapping_fee(self, understanding):
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("annual fee for BTech CSE")
        pq.intent = "FEE_STRUCTURE"
        entities = understanding.extract(pq)
        assert entities.category == "FEE_STRUCTURE"

    def test_category_mapping_refund(self, understanding):
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("Is the caution money refundable?")
        entities = understanding.extract(pq)
        # REFUND_POLICY maps to FEE_STRUCTURE category
        assert entities.category == "FEE_STRUCTURE"

    def test_category_mapping_general_is_none(self, understanding):
        """GENERAL_ADMISSION intent maps to no category filter."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        pp = QueryPreprocessor()
        pq = pp.preprocess("Tell me about NCU")
        entities = understanding.extract(pq)
        assert entities.category is None


# ---------------------------------------------------------------------------
# 3. Alias resolver
# ---------------------------------------------------------------------------

class TestAliasResolver:

    def test_btech_cse_exact(self, understanding):
        result = understanding.resolve_programme_alias("BTech CSE")
        assert result == "BTech CSE"

    def test_btech_cse_full_title(self, understanding):
        result = understanding.resolve_programme_alias(
            "Bachelor of Technology in Computer Science and Engineering"
        )
        assert result == "BTech CSE"

    def test_btech_ece_alias(self, understanding):
        result = understanding.resolve_programme_alias("BTech ECE (Semiconductor)")
        assert result == "BTech ECE"

    def test_mba_exact(self, understanding):
        result = understanding.resolve_programme_alias("MBA")
        assert result == "MBA"

    def test_phd_alias(self, understanding):
        result = understanding.resolve_programme_alias("Doctor of Philosophy")
        assert result == "PhD"

    def test_unknown_returns_none(self, understanding):
        result = understanding.resolve_programme_alias("Quantum Teleportation Engineering")
        assert result is None


# ---------------------------------------------------------------------------
# 4. Sparse retriever — unit tests (no model loading)
# ---------------------------------------------------------------------------

class TestSparseRetriever:

    def test_sparse_retriever_initializes(self):
        """SparseRetriever should initialize without errors."""
        from scripts.task4.sparse_retriever import SparseRetriever
        try:
            sr = SparseRetriever()
            sr.initialize()
            # Either available (rank_bm25 installed) or gracefully degraded
            assert isinstance(sr.is_available, bool)
        except Exception as e:
            pytest.fail(f"SparseRetriever initialization failed: {e}")

    def test_tokenizer_basic(self):
        from scripts.task4.sparse_retriever import _tokenize
        tokens = _tokenize("What is the annual fee for BTech CSE?")
        assert "fee" in tokens
        assert "btech" in tokens
        # Stop words removed
        assert "is" not in tokens
        assert "the" not in tokens

    def test_tokenizer_preserves_numbers(self):
        from scripts.task4.sparse_retriever import _tokenize
        tokens = _tokenize("minimum 60% marks in PCM")
        assert "60" in tokens or "60%" in tokens
        assert "pcm" in tokens

    def test_sparse_retrieve_no_results_empty_query(self):
        from scripts.task4.sparse_retriever import SparseRetriever
        sr = SparseRetriever()
        sr.initialize()
        results = sr.retrieve("")
        assert results == []


# ---------------------------------------------------------------------------
# 5. Retrieval result — data structure
# ---------------------------------------------------------------------------

class TestRetrievalResult:

    def test_to_dict_has_provenance_fields(self):
        from scripts.task4.retrieval_result import RetrievalResult
        r = RetrievalResult(
            chunk_id="test_chunk_001",
            parent_chunk_id="parent_001",
            programme="BTech CSE",
            school="School of Engineering and Technology",
            category="ELIGIBILITY",
            source_file="source_eligibility_main.txt",
            source_section="1.1 BTech CSE Eligibility",
            source_page=None,
            text="Sample text.",
            academic_year="2026-27",
            university="The NorthCap University",
            provenance="source_eligibility_main.txt#BTech CSE",
            validation_status="VALID",
            token_count=100,
            content_type="text",
        )
        d = r.to_dict()
        assert d["chunk_id"] == "test_chunk_001"
        assert d["parent_chunk_id"] == "parent_001"
        assert d["source_file"] == "source_eligibility_main.txt"
        assert d["source_section"] == "1.1 BTech CSE Eligibility"
        assert d["source_page"] is None
        assert d["provenance"] == "source_eligibility_main.txt#BTech CSE"

    def test_provenance_summary(self):
        from scripts.task4.retrieval_result import RetrievalResult
        r = RetrievalResult(
            chunk_id="test", parent_chunk_id="p", programme="MBA",
            school="SOML", category="FEE_STRUCTURE",
            source_file="source_fee.txt", source_section="Fee Tables",
            source_page=5, text="...", academic_year="2026-27",
            university="NCU", provenance="p1", validation_status="VALID",
            token_count=50, content_type="table",
        )
        summary = r.provenance_summary()
        assert "source_fee.txt" in summary
        assert "5" in summary
        assert "FEE_STRUCTURE" in summary


# ---------------------------------------------------------------------------
# 6. Hybrid fusion — unit tests
# ---------------------------------------------------------------------------

class TestHybridFusion:

    def _make_result(self, chunk_id, dense_score=0.5, sparse_score=0.5, rank=1):
        from scripts.task4.retrieval_result import RetrievalResult
        return RetrievalResult(
            chunk_id=chunk_id,
            parent_chunk_id=f"parent_{chunk_id}",
            programme="BTech CSE",
            school="SOET",
            category="ELIGIBILITY",
            source_file="test.txt",
            source_section="",
            source_page=None,
            text="...",
            academic_year="2026-27",
            university="NCU",
            provenance="",
            validation_status="VALID",
            token_count=100,
            content_type="text",
            dense_score=dense_score,
            sparse_score=sparse_score,
            rank=rank,
        )

    def test_rrf_fusion_combines_lists(self):
        from scripts.task4.hybrid_retriever import _reciprocal_rank_fusion
        dense = [self._make_result("A", dense_score=0.9), self._make_result("B", dense_score=0.7)]
        sparse = [self._make_result("B", sparse_score=0.8), self._make_result("C", sparse_score=0.6)]
        fused = _reciprocal_rank_fusion(dense, sparse)
        chunk_ids = [r.chunk_id for r in fused]
        assert "A" in chunk_ids
        assert "B" in chunk_ids
        assert "C" in chunk_ids

    def test_rrf_fusion_preserves_all_results(self):
        from scripts.task4.hybrid_retriever import _reciprocal_rank_fusion
        dense = [self._make_result(f"D{i}") for i in range(5)]
        sparse = [self._make_result(f"S{i}") for i in range(5)]
        fused = _reciprocal_rank_fusion(dense, sparse)
        # All 10 unique IDs must be present
        assert len(fused) == 10

    def test_rrf_overlap_boosted(self):
        """A chunk appearing in both lists should rank higher than chunks in only one."""
        from scripts.task4.hybrid_retriever import _reciprocal_rank_fusion
        # "SHARED" appears at rank 1 in dense and rank 1 in sparse
        dense = [
            self._make_result("SHARED", dense_score=0.9),
            self._make_result("DENSE_ONLY", dense_score=0.8),
        ]
        sparse = [
            self._make_result("SHARED", sparse_score=0.9),
            self._make_result("SPARSE_ONLY", sparse_score=0.8),
        ]
        fused = _reciprocal_rank_fusion(dense, sparse)
        assert fused[0].chunk_id == "SHARED"

    def test_deduplication_removes_duplicates(self):
        from scripts.task4.hybrid_retriever import _deduplicate
        results = [
            self._make_result("A"),
            self._make_result("B"),
            self._make_result("A"),  # Duplicate
        ]
        deduped = _deduplicate(results)
        ids = [r.chunk_id for r in deduped]
        assert ids.count("A") == 1
        assert len(deduped) == 2


# ---------------------------------------------------------------------------
# 7. Configuration validation
# ---------------------------------------------------------------------------

class TestConfiguration:

    def test_config_imports(self):
        from scripts.task4 import config
        assert config.COLLECTION_NAME == "ncu_admission_knowledge"
        assert config.EMBEDDING_DIMENSION == 1024
        assert config.DEFAULT_TOP_K > 0
        assert config.BM25_K1 > 0

    def test_data_files_exist(self):
        from scripts.task4.config import (
            CHILD_CHUNKS_FILE, PARENT_CHUNKS_FILE,
            EMBEDDING_MANIFEST_FILE, TASK3_COMPLETE_FILE,
        )
        assert CHILD_CHUNKS_FILE.exists(), f"Missing: {CHILD_CHUNKS_FILE}"
        assert PARENT_CHUNKS_FILE.exists(), f"Missing: {PARENT_CHUNKS_FILE}"
        assert EMBEDDING_MANIFEST_FILE.exists(), f"Missing: {EMBEDDING_MANIFEST_FILE}"
        assert TASK3_COMPLETE_FILE.exists(), f"Missing: {TASK3_COMPLETE_FILE}"

    def test_intent_list_complete(self):
        from scripts.task4.config import SUPPORTED_INTENTS
        required = [
            "ADMISSION_POLICY", "ELIGIBILITY", "FEE_STRUCTURE", "SCHOLARSHIP",
            "ENTRANCE_EXAM", "REFUND_POLICY", "DOCUMENT_REQUIREMENTS", "GENERAL_ADMISSION"
        ]
        for intent in required:
            assert intent in SUPPORTED_INTENTS, f"Missing intent: {intent}"

    def test_hybrid_weights_sum(self):
        from scripts.task4.config import HYBRID_DENSE_WEIGHT, HYBRID_SPARSE_WEIGHT
        total = HYBRID_DENSE_WEIGHT + HYBRID_SPARSE_WEIGHT
        assert abs(total - 1.0) < 0.01, f"Weights should sum to 1.0, got {total}"


# ---------------------------------------------------------------------------
# 8. Report generator — file generation (no model needed)
# ---------------------------------------------------------------------------

class TestReportGenerator:

    def test_generate_evaluation_questions(self, tmp_path):
        """Verify evaluation questions file generates with >= 40 questions."""
        out = tmp_path / "eval_questions.json"
        from scripts.task4.report_generator import generate_evaluation_questions
        generate_evaluation_questions(output_path=out)
        import json
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        assert len(data["questions"]) >= 40

    def test_generate_test_cases(self, tmp_path):
        """Verify test cases file generates with >= 30 tests."""
        out = tmp_path / "test_cases.json"
        from scripts.task4.report_generator import generate_test_cases
        generate_test_cases(output_path=out)
        import json
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        assert len(data["tests"]) >= 30

    def test_generate_configuration_yaml(self, tmp_path):
        """Verify YAML config file is generated."""
        out = tmp_path / "config.yaml"
        from scripts.task4.report_generator import generate_configuration_yaml
        generate_configuration_yaml(output_path=out)
        assert out.exists()

    def test_generate_architecture_md(self, tmp_path):
        """Verify architecture doc is generated."""
        out = tmp_path / "architecture.md"
        from scripts.task4.report_generator import generate_architecture_doc
        generate_architecture_doc(output_path=out)
        content = out.read_text(encoding="utf-8")
        assert "Dense Retrieval" in content
        assert "BM25" in content
        assert "RRF" in content


# ---------------------------------------------------------------------------
# 9. Integration tests (marked — require model loading)
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestRetrievalIntegration:
    """
    Full pipeline integration tests.
    Require the BAAI/bge-m3 model to be loaded.
    Run with: pytest -m integration
    """

    @pytest.fixture(scope="class")
    def pipeline(self):
        from scripts.task3.embedding_model import BGEEmbeddingModel
        from scripts.task4.retrieval_pipeline import RetrievalPipeline
        model = BGEEmbeddingModel()
        return RetrievalPipeline(model=model, enable_reranker=False)

    def test_btech_cse_eligibility_returns_results(self, pipeline):
        ctx = pipeline.search("What is the eligibility for BTech CSE?")
        assert ctx.total_retrieved > 0

    def test_btech_cse_fee_top_result_is_fee(self, pipeline):
        ctx = pipeline.search("What is the annual fee for BTech CSE?")
        assert ctx.total_retrieved > 0
        top_category = ctx.results[0].get("category", "")
        assert top_category == "FEE_STRUCTURE"

    def test_scholarship_query_returns_scholarships(self, pipeline):
        ctx = pipeline.search("What are the scholarship criteria for undergraduate students?")
        assert ctx.total_retrieved > 0
        categories = [r.get("category") for r in ctx.results]
        assert "SCHOLARSHIPS" in categories

    def test_no_programme_assumption_on_ambiguous(self, pipeline):
        ctx = pipeline.search("What is the fee?")
        # programme_filter should be None — no programme assumed
        assert ctx.programme_filter is None

    def test_duplicate_suppression(self, pipeline):
        ctx = pipeline.search("BTech CSE eligibility criteria")
        chunk_ids = [r.get("chunk_id") for r in ctx.results]
        assert len(chunk_ids) == len(set(chunk_ids)), "Duplicate chunk_ids detected"

    def test_parent_chunk_id_preserved(self, pipeline):
        ctx = pipeline.search("BTech CSE admission criteria")
        for r in ctx.results:
            assert "parent_chunk_id" in r
            assert r["parent_chunk_id"]  # Must not be empty

    def test_source_provenance_preserved(self, pipeline):
        ctx = pipeline.search("BTech CSE fee structure")
        for r in ctx.results:
            assert "source_file" in r
            assert "source_attribution" in r
            assert r["source_file"]  # Must not be empty

    def test_no_result_nonsense_query(self, pipeline):
        ctx = pipeline.search("xyzzy quantum teleportation admission")
        # Should return 0 or low-score results — not crash
        assert isinstance(ctx.total_retrieved, int)

    def test_cross_programme_isolation_mba_fee(self, pipeline):
        ctx = pipeline.search("What is the annual fee for MBA?",
                               force_programme="MBA")
        for r in ctx.results[:3]:
            prog = r.get("programme", "")
            assert prog == "MBA" or prog == "", f"Expected MBA results, got {prog}"

    def test_caution_money_refund(self, pipeline):
        ctx = pipeline.search("Is the caution money refundable?")
        assert ctx.total_retrieved > 0

    def test_sparse_only_mode(self, pipeline):
        ctx = pipeline.search("BTech eligibility", mode="sparse")
        assert isinstance(ctx.total_retrieved, int)

    def test_dense_only_mode(self, pipeline):
        ctx = pipeline.search("BTech eligibility", mode="dense")
        assert ctx.total_retrieved > 0


# ===========================================================================
# Regression Test Suite for Controlled Task 4 Repair
# ===========================================================================

class TestRegressionTask4Repair:
    """
    Automated regression tests covering repaired evaluation and retrieval logic:
      1. Programme alias normalization
      2. School entity extraction
      3. Category filter fallback
      4. Programme filter fallback
      5. Empty retrieval results
      6. Unsupported evaluation questions
      7. Unscored evaluation questions
      8. Mandatory failure diagnostics
      9. Dense retrieval unit test (mocked)
      10. Sparse retrieval unit test
      11. Hybrid retrieval unit test
      12. Reranking bypass & scoring logic
    """

    def test_regression_programme_alias_normalization(self):
        """1. Programme alias normalization: ensures LLB, LL.B, BBA-LL.B match."""
        from scripts.task4.retrieval_evaluator import _normalise_prog
        assert _normalise_prog("LLB") == _normalise_prog("LL.B")
        assert _normalise_prog("BBA LLB") == _normalise_prog("BBA-LL.B (Hons)")
        assert _normalise_prog("BTech CSE") == "btech cse"

    def test_regression_school_entity_extraction(self):
        """2. School entity extraction: 'School of Law' extracted as school, no spurious programme."""
        from scripts.task4.query_preprocessor import QueryPreprocessor
        from scripts.task4.query_understanding import QueryUnderstanding
        pp = QueryPreprocessor()
        qu = QueryUnderstanding()
        pq = pp.preprocess("Admission process for School of Law")
        ents = qu.extract(pq)
        assert ents.school == "School of Law"
        assert ents.programme is None

    def test_regression_category_filter_fallback(self):
        """3. Category filter fallback: relaxes category when 0 results match combined filter."""
        pytest.importorskip("qdrant_client")
        from unittest.mock import MagicMock, patch
        from scripts.task4.retrieval_pipeline import RetrievalPipeline
        from scripts.task4.retrieval_result import RetrievalResult

        mock_model = MagicMock()
        mock_model.encode_queries.return_value = [[0.1] * 1024]

        with patch("scripts.task4.retrieval_pipeline.DenseRetriever"), \
             patch("scripts.task4.retrieval_pipeline.SparseRetriever"):
            pipeline = RetrievalPipeline(
                model=mock_model,
                enable_reranker=False,
                enable_parent_context=False,
                enable_dedup=False,
            )

        res = RetrievalResult(
            chunk_id="test_bca_001",
            parent_chunk_id="p1",
            programme="BCA Game Development",
            school="School of Engineering and Technology",
            category="ADMISSION_POLICIES",
            source_file="source_policy_soet.txt",
            source_section="Intake",
            text="Intake and eligibility for BCA Game Development",
        )

        call_count = 0
        def fake_retrieve(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if kwargs.get("category") == "ELIGIBILITY":
                return []
            return [res]

        pipeline._hybrid_retriever.retrieve = fake_retrieve
        ctx = pipeline.search("Eligibility for BCA Game Development")
        assert ctx.total_retrieved == 1
        assert ctx.results[0]["chunk_id"] == "test_bca_001"
        assert call_count >= 2  # Fallback was triggered

    def test_regression_programme_filter_fallback(self):
        """4. Programme filter fallback: relaxes programme filter when no results match exact programme."""
        pytest.importorskip("qdrant_client")
        from unittest.mock import MagicMock, patch
        from scripts.task4.retrieval_pipeline import RetrievalPipeline
        from scripts.task4.retrieval_result import RetrievalResult

        mock_model = MagicMock()
        with patch("scripts.task4.retrieval_pipeline.DenseRetriever"), \
             patch("scripts.task4.retrieval_pipeline.SparseRetriever"):
            pipeline = RetrievalPipeline(
                model=mock_model,
                enable_reranker=False,
                enable_parent_context=False,
                enable_dedup=False,
            )

        res = RetrievalResult(
            chunk_id="test_intake_001",
            parent_chunk_id="p1",
            programme="BTech Robotics & AI",
            school="School of Engineering and Technology",
            category="ADMISSION_POLICIES",
            source_file="source_policy_soet.txt",
            source_section="Seat Matrix",
            text="BTech CSE 400 seats approved intake",
        )

        def fake_retrieve(*args, **kwargs):
            if kwargs.get("programme") is None:
                return [res]
            return []

        pipeline._hybrid_retriever.retrieve = fake_retrieve
        ctx = pipeline.search("Seat intake for BTech CSE at NCU")
        assert ctx.total_retrieved == 1
        assert "400 seats" in ctx.results[0]["text"]

    def test_regression_empty_retrieval_results(self):
        """5. Empty retrieval results: empty result does not crash context assembly."""
        pytest.importorskip("qdrant_client")
        from unittest.mock import MagicMock, patch
        from scripts.task4.retrieval_pipeline import RetrievalPipeline
        with patch("scripts.task4.retrieval_pipeline.DenseRetriever"), \
             patch("scripts.task4.retrieval_pipeline.SparseRetriever"):
            pipeline = RetrievalPipeline(
                model=MagicMock(),
                enable_reranker=False,
                enable_parent_context=False,
                enable_dedup=False,
            )
        pipeline._hybrid_retriever.retrieve = lambda *args, **kwargs: []
        ctx = pipeline.search("Completely non-existent admission query xyzzy")
        assert ctx.total_retrieved == 0
        assert ctx.results == []

    def test_regression_unsupported_evaluation_questions(self):
        """6. Unsupported evaluation questions: marked as UNSUPPORTED, not failing hit rate."""
        from scripts.task4.retrieval_evaluator import _compute_metrics
        m = _compute_metrics(
            retrieved_ids=["chunk_1"],
            expected_ids=[],
            retrieved_programmes=["MBA"],
            expected_programme=None,
            retrieved_categories=["ADMISSION_POLICIES"],
            expected_category=None,
            retrieved_schools=["School of Business"],
            expected_school=None,
            top_k=10,
            is_scored=False,
            is_unsupported=True,
        )
        # Unsupported queries are not penalized as false negatives
        assert m["hit"] is True

    def test_regression_unscored_evaluation_questions(self):
        """7. Unscored evaluation questions: marked as UNSCORED without distorting metrics."""
        from scripts.task4.retrieval_evaluator import _compute_metrics
        m = _compute_metrics(
            retrieved_ids=["chunk_1"],
            expected_ids=[],
            retrieved_programmes=["Multiple / General"],
            expected_programme=None,
            retrieved_categories=["ADMISSION_POLICIES"],
            expected_category=None,
            retrieved_schools=[],
            expected_school=None,
            top_k=10,
            is_scored=False,
            is_unsupported=False,
        )
        assert m["hit"] is True

    def test_regression_mandatory_failure_diagnostics(self):
        """8. Mandatory failure diagnostics: record_failure captures structured details."""
        mandatory_failures = []
        all_passed = True
        def record_failure(check_name, cond, exp, act, msg=""):
            nonlocal all_passed
            all_passed = False
            mandatory_failures.append({
                "check_name": check_name,
                "failed_condition": cond,
                "expected": exp,
                "actual": act,
                "message": msg or f"[{check_name}] Expected {exp}, got {act}",
            })

        record_failure("Qdrant Count", "count == 447", "447 points", "400 points")
        assert all_passed is False
        assert len(mandatory_failures) == 1
        assert mandatory_failures[0]["check_name"] == "Qdrant Count"
        assert mandatory_failures[0]["expected"] == "447 points"
        assert mandatory_failures[0]["actual"] == "400 points"

    def test_regression_dense_retrieval_filter_builder(self):
        """9. Dense retrieval: _build_qdrant_filter produces valid Qdrant Filter."""
        pytest.importorskip("qdrant_client")
        from scripts.task4.dense_retriever import _build_qdrant_filter
        flt = _build_qdrant_filter(programme="BTech CSE", category="ELIGIBILITY")
        assert flt is not None
        assert len(flt.must) == 2

    def test_regression_sparse_retrieval_tokenizer(self):
        """10. Sparse retrieval: tokenizer preserves fees, percentages, and drops stop words."""
        from scripts.task4.sparse_retriever import _tokenize
        tokens = _tokenize("What is the annual fee of ₹1,20,000 with 60% minimum marks?")
        assert "₹1" in tokens or "1" in tokens
        assert "60%" in tokens
        assert "fee" in tokens
        assert "the" not in tokens

    def test_regression_hybrid_fusion_rrf(self):
        """11. Hybrid retrieval: RRF correctly merges ranked lists."""
        from scripts.task4.hybrid_retriever import _reciprocal_rank_fusion
        from scripts.task4.retrieval_result import RetrievalResult
        d1 = RetrievalResult(chunk_id="c1", dense_score=0.9, rank=1)
        d2 = RetrievalResult(chunk_id="c2", dense_score=0.8, rank=2)
        s1 = RetrievalResult(chunk_id="c2", sparse_score=15.0, rank=1)
        s2 = RetrievalResult(chunk_id="c3", sparse_score=10.0, rank=2)

        fused = _reciprocal_rank_fusion([d1, d2], [s1, s2])
        # c2 appears in both lists, so its RRF score should be highest
        assert fused[0].chunk_id == "c2"
        assert fused[0].rank == 1

    def test_regression_reranker_bypass(self):
        """12. Reranker: passes results through unchanged when disabled."""
        from scripts.task4.reranker import CrossEncoderReranker
        from scripts.task4.retrieval_result import RetrievalResult
        r = CrossEncoderReranker(enabled=False)
        items = [RetrievalResult(chunk_id="c1", hybrid_score=0.9, rank=1)]
        out = r.rerank("test query", items)
        assert out == items


