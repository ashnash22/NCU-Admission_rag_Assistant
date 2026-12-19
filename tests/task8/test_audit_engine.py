"""
test_audit_engine.py — Automated Unit Tests for Audit Engine & Root Cause Analysis.

Verifies:
- AuditEngine end-to-end execution on sample queries.
- Distinction between retrieved chunks, context chunks, and cited chunks.
- Diagnostic classification accuracy across Categories A, B, C, D.
"""

import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

from scripts.task8.audit_engine import AuditEngine, RootCauseAnalyzer


@pytest.fixture(scope="module")
def engine():
    return AuditEngine(retrieval_mode="sparse", provider_name="mock")


class TestAuditEngine:

    def test_run_btech_eligibility_question(self, engine):
        payload = engine.run_question("Q001")
        assert payload["question_id"] == "Q001"
        assert payload["abstained"] is False
        assert len(payload["retrieved_chunks"]) > 0
        assert "answer" in payload
        assert len(payload["answer"].strip()) > 30

    def test_chunk_distinction_flags(self, engine):
        payload = engine.run_question("Q001")
        chunks = payload["retrieved_chunks"]
        for c in chunks:
            assert "is_selected_for_context" in c
            assert "is_cited_in_answer" in c
            assert "supports_claims" in c
            assert "rank" in c

    def test_unsupported_query_abstains(self, engine):
        payload = engine.run_question("Q126")  # MBBS query
        assert payload["question_id"] == "Q126"
        assert payload["abstained"] is True
        assert "sufficient verified information" in payload["answer"]

    def test_conflict_preservation_on_btech_cse_fee(self, engine):
        payload = engine.run_question("Q049")  # BTech CSE fee query
        ans = payload["answer"]
        assert payload["abstained"] is False
        assert ("2,95,000" in ans or "3,27,500" in ans)


class TestRootCauseAnalyzer:

    def test_detect_empty_retrieval(self):
        diags = RootCauseAnalyzer.analyze(
            query="Random query",
            programme="BTech CSE",
            academic_year="2026-27",
            category="ELIGIBILITY",
            retrieved_chunks=[],
            context_chunks=[],
            cited_citations=[],
            answer="None",
            abstained=True,
            abstention_reason="Empty",
            conflicts=[],
            ground_truth={"should_abstain": False},
        )
        assert any(d["code"] == "A1_EMPTY_RETRIEVAL" for d in diags)

    def test_detect_numerical_missing_in_fee_query(self):
        chunk_without_fee = {
            "chunk_id": "c1",
            "text": "The department offers great faculty and modern laboratory facilities.",
            "source_file": "source_policy.txt",
        }
        diags = RootCauseAnalyzer.analyze(
            query="What is the fee for BTech CSE?",
            programme="BTech CSE",
            academic_year="2026-27",
            category="Tuition Fees",
            retrieved_chunks=[chunk_without_fee],
            context_chunks=[chunk_without_fee],
            cited_citations=[],
            answer="Some answer",
            abstained=False,
            abstention_reason=None,
            conflicts=[],
            ground_truth={"should_abstain": False},
        )
        assert any(d["code"] == "B1_NUMERICAL_DATA_MISSING" for d in diags)

    def test_detect_unnecessary_abstention(self):
        chunk = {
            "chunk_id": "c1",
            "text": "BTech CSE eligibility requires 50% in 10+2 with PCM.",
            "source_file": "source_policy_soet.txt",
        }
        diags = RootCauseAnalyzer.analyze(
            query="What is BTech eligibility?",
            programme="BTech CSE",
            academic_year="2026-27",
            category="ELIGIBILITY",
            retrieved_chunks=[chunk],
            context_chunks=[chunk],
            cited_citations=[],
            answer="I abstain.",
            abstained=True,
            abstention_reason="Insufficient evidence",
            conflicts=[],
            ground_truth={"should_abstain": False},
        )
        assert any(d["code"] == "D1_UNNECESSARY_ABSTENTION" for d in diags)

    def test_detect_failed_to_abstain(self):
        diags = RootCauseAnalyzer.analyze(
            query="What is MBBS cutoff?",
            programme="MBBS",
            academic_year="2026-27",
            category="ELIGIBILITY",
            retrieved_chunks=[],
            context_chunks=[],
            cited_citations=[],
            answer="The MBBS cutoff is 500 marks.",
            abstained=False,
            abstention_reason=None,
            conflicts=[],
            ground_truth={"should_abstain": True},
        )
        assert any(d["code"] == "D2_FAILED_TO_ABSTAIN" for d in diags)
