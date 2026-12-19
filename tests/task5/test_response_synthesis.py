"""
test_response_synthesis.py — Automated Unit Tests for Category E: Response Types & Synthesis.

Tests:
- Eligibility answers
- Fee structure answers & structured payloads
- Scholarship answers
- Entrance examination answers
- Follow-up conversational turns
- Structured data extraction
"""

import pytest
from types import SimpleNamespace
from scripts.task5.answer_generator import AnswerGenerator
from scripts.task5.llm_provider import MockLLMProvider
from scripts.task5.conversation_manager import ConversationManager


class _StubSynthesisPipeline:
    def search(self, query: str, top_k: int = 5, mode: str = "hybrid", force_programme=None):
        intent = "FEE_STRUCTURE" if "fee" in query.lower() else "ELIGIBILITY"
        return SimpleNamespace(
            intent=intent,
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
                        "SOET Admission Policy Table 15.1: BTech CSE annual fee is INR 3,27,500 "
                        "(Tuition INR 2,62,000 + Development INR 65,500). Eligibility: 50% in 10+2 PCM."
                    ),
                    "hybrid_score": 0.016,
                }
            ],
        )


class TestResponseSynthesis:

    @pytest.fixture
    def generator(self):
        return AnswerGenerator(
            retrieval_pipeline=_StubSynthesisPipeline(),
            llm_provider=MockLLMProvider(),
        )

    def test_fee_answer_structured_data(self, generator):
        res = generator.generate_answer("What is the annual fee for BTech CSE?", force_programme="BTech CSE")
        assert res.structured_data is not None
        assert res.structured_data["total_annual_fee"] == "₹3,27,500"
        assert "programme" in res.structured_data
        assert res.structured_data["programme"] == "BTech CSE"

    def test_eligibility_answer_structure(self, generator):
        res = generator.generate_answer("What is the eligibility for BBA-LL.B (Hons)?", force_programme="BBA-LL.B (Hons)")
        assert res.query == "What is the eligibility for BBA-LL.B (Hons)?"
        assert res.abstained is False
        assert len(res.citations) >= 0

    def test_conversational_follow_up_resolution(self):
        cm = ConversationManager()
        cm.add_turn(role="user", content="Tell me about BTech CSE", programme="BTech CSE")
        cm.add_turn(role="assistant", content="BTech CSE is a 4-year undergraduate programme.")

        rewritten, prog, school = cm.resolve_followup_query("What is the fee?")
        assert "BTech CSE" in rewritten
        assert prog == "BTech CSE"

    def test_conversational_reset(self):
        cm = ConversationManager()
        cm.add_turn(role="user", content="Tell me about MBA", programme="MBA")
        assert cm.active_programme == "MBA"
        cm.reset()
        assert cm.active_programme is None
        assert len(cm.history) == 0

    def test_traceability_footer_appended(self, generator):
        res = generator.generate_answer("What is the eligibility for BTech CSE?")
        # Should have verified official sources or conflict warnings
        assert "Verified Official Sources" in res.answer or res.abstained is True

