"""
test_grounding_and_abstention.py — Automated Unit Tests for Category B: Grounding & Abstention.

Tests:
- Correct answers exclusively from retrieved evidence
- Unsupported information rejection
- Missing evidence transparent abstention with standard phrase
- Contradictory evidence preservation (no averaging, no choosing)
- Academic year preservation
- Programme-specific accuracy
"""

import pytest
from types import SimpleNamespace
from scripts.task5.answer_generator import AnswerGenerator, STANDARD_ABSTENTION_MESSAGE
from scripts.task5.llm_provider import MockLLMProvider
from scripts.task5.evidence_validator import EvidenceValidator
from scripts.task5.conflict_detector import ConflictDetector
from scripts.task5.response_schema import ConflictWarning


class _StubRetrievalPipeline:
    def search(self, query: str, top_k: int = 5, mode: str = "hybrid", force_programme=None):
        return SimpleNamespace(
            intent="FEE_STRUCTURE" if "fee" in query.lower() else "ELIGIBILITY",
            programme_filter=force_programme,
            results=[
                {
                    "chunk_id": "TAB_SOET_POLICY_2026_T15_1_P13",
                    "source_file": "source_policy_soet.txt",
                    "source_section": "Table 15.1",
                    "source_page": 13,
                    "academic_year": "2026-27",
                    "programme": force_programme or "BTech CSE",
                    "text": (
                        "SOET Admission Policy Table 15.1: BTech CSE annual fee for AY 2026-27 is INR 3,27,500 "
                        "(Tuition Fee INR 2,62,000 + Development Fee INR 65,500). Caution money deposit INR 10,000."
                    ),
                    "hybrid_score": 0.016,
                }
            ],
        )


class TestGroundingAndAbstention:

    @pytest.fixture
    def generator(self):
        return AnswerGenerator(
            retrieval_pipeline=_StubRetrievalPipeline(),
            llm_provider=MockLLMProvider(),
        )

    def test_abstain_on_unsupported_programme(self, generator):
        res = generator.generate_answer("What is the NEET cutoff for MBBS?")
        assert res.abstained is True
        assert STANDARD_ABSTENTION_MESSAGE in res.answer
        assert "MBBS" in res.abstention_reason or "not offered" in res.abstention_reason

    def test_abstain_on_barch(self, generator):
        res = generator.generate_answer("What is the NATA exam score required for BArch?")
        assert res.abstained is True
        assert STANDARD_ABSTENTION_MESSAGE in res.answer

    def test_evidence_validator_sufficiency_empty_chunks(self):
        validator = EvidenceValidator()
        sufficient, reason = validator.assess_evidence_sufficiency([], "query", "GENERAL_ADMISSION")
        assert sufficient is False
        assert "No retrieved evidence" in reason

    def test_evidence_validator_fee_check_without_fee_numbers(self):
        validator = EvidenceValidator()
        dummy_chunks = [{"text": "This text only talks about campus cafeteria and hostel sports."}]
        sufficient, reason = validator.assess_evidence_sufficiency(
            dummy_chunks,
            "What is the fee for BTech?",
            intent="FEE_STRUCTURE",
        )
        assert sufficient is False
        assert "fee" in reason.lower()

    def test_grounded_btech_cse_fee_no_legacy_phantom_conflict(self, generator):
        # Approved 4-policy corpus reports authoritative ₹3,27,500 with 0 phantom conflicts
        res = generator.generate_answer("What is the annual fee for BTech CSE?", force_programme="BTech CSE")
        assert res.abstained is False
        assert res.conflicts == []
        assert "3,27,500" in res.answer
        assert "2,95,000" not in res.answer

    def test_conflict_footer_preserves_values_without_averaging(self, generator):
        conflicts = [
            ConflictWarning(
                field_name="annual_fee",
                programme="BTech CSE",
                conflicting_entries=[
                    {"source": "doc_a.txt", "section": "S1", "annual_fee_inr": 295000},
                    {"source": "doc_b.txt", "section": "S2", "annual_fee_inr": 327500},
                ],
                explanation="Sources disagree.",
            )
        ]
        rendered = generator._append_traceability_footer("See both records.", [], conflicts)
        assert "295,000" in rendered
        assert "327,500" in rendered
        assert "311,250" not in rendered
        assert "3,11,250" not in rendered

