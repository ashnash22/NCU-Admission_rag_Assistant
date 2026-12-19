"""
test_deep_synthesis.py — Automated Unit Tests for Phase 8 End-to-End Deep Answer Synthesizer.
"""

from types import SimpleNamespace
import pytest
from scripts.task9.deep_answer_synthesizer import DeepAnswerSynthesizer
from scripts.task5.llm_provider import MockLLMProvider


class _StubDeepRetrievalPipeline:
    def search(self, query: str, top_k: int = 8, mode: str = "hybrid", force_programme=None):
        return SimpleNamespace(
            intent="FEE_STRUCTURE" if "fee" in query.lower() else ("SCHOLARSHIP" if "scholarship" in query.lower() else "ELIGIBILITY"),
            programme_filter=force_programme,
            results=[
                {
                    "chunk_id": "CHK_SOET_POLICY_2026_P03_005",
                    "source_file": "source_policy_soet.txt",
                    "source_section": "Eligibility & Fee Structure",
                    "source_page": 3,
                    "academic_year": "2026-27",
                    "programme": force_programme or "BTech CSE",
                    "text": (
                        "BTech CSE Eligibility: Passed 10+2 with Physics and Mathematics compulsory, minimum 50% marks. "
                        "Annual Fee INR 3,27,500 (Tuition INR 2,62,000 + Development INR 65,500). "
                        "100% tuition fee waiver merit scholarship for 95% and above in 10+2."
                    ),
                    "hybrid_score": 0.016,
                }
            ],
        )


class TestDeepSynthesis:

    @pytest.fixture
    def synthesizer(self):
        return DeepAnswerSynthesizer(
            retrieval_pipeline=_StubDeepRetrievalPipeline(),
            llm_provider=MockLLMProvider(),
            detail_mode="thorough",
        )

    def test_e2e_eligibility_synthesis(self, synthesizer):
        res = synthesizer.generate_deep_answer("What are the eligibility criteria for BTech CSE?")
        assert res["abstained"] is False
        assert len(res["answer"]) > 50
        assert "Physics" in res["answer"] or "Mathematics" in res["answer"]
        assert len(res["citations"]) > 0
        assert res["completeness_metrics"]["overall_completeness_score"] >= 0.65

    def test_e2e_fee_grounded_synthesis(self, synthesizer):
        res = synthesizer.generate_deep_answer("What is the annual fee for BTech CSE?")
        assert res["abstained"] is False
        assert res["conflicts"] == []
        assert "3,27,500" in res["answer"]
        assert "2,95,000" not in res["answer"]

    def test_e2e_abstention_on_unsupported_programme(self, synthesizer):
        res = synthesizer.generate_deep_answer("What is the fee for MBBS course?")
        assert res["abstained"] is True
        assert "not offered or verified" in res["answer"].lower() or "could not find sufficient" in res["answer"].lower()
        assert len(res["citations"]) == 0

    def test_e2e_multi_chunk_context_telemetry(self, synthesizer):
        res = synthesizer.generate_deep_answer("What scholarships are offered for students scoring 95%?")
        ctx_meta = res["context_metadata"]
        assert "included_chunks" in ctx_meta
        assert "excluded_chunks" in ctx_meta
        assert "total_estimated_tokens" in ctx_meta
        assert res["prompt_sent_to_llm"] is not None
        assert "<retrieved_evidence>" in res["prompt_sent_to_llm"]
