"""
test_completeness_validator.py — Automated Unit Tests for Phase 6 Completeness Validator & Repair.
"""

import pytest
from scripts.task9.completeness_validator import AnswerCompletenessValidator
from scripts.task9.evidence_coverage_evaluator import EvidenceCoverageEvaluator
from scripts.task5.llm_provider import MockLLMProvider


class TestCompletenessValidator:

    @pytest.fixture
    def validator(self):
        evaluator = EvidenceCoverageEvaluator()
        return AnswerCompletenessValidator(evaluator=evaluator, min_completeness=0.65, enable_repair=True)

    def test_completeness_validator_skips_complete_answer(self, validator):
        chunks = [{"chunk_id": "c1", "source_file": "src.txt", "text": "10+2 with Physics and Mathematics. 50% marks."}]
        answer = "Candidates must have passed 10+2 examination from a recognized board with minimum 50% marks. Physics and Mathematics are compulsory."
        
        res = validator.validate_and_repair(
            q_id="Q001",
            query="What are the BTech requirements?",
            initial_answer=answer,
            retrieved_chunks=chunks,
            citations=["cit1"],
            evidence_text="10+2 PCM 50%",
            llm_provider=MockLLMProvider(),
        )
        assert res["was_repaired"] is False
        assert res["final_answer"] == answer

    def test_completeness_validator_triggers_repair_on_shallow_answer(self, validator):
        chunks = [{"chunk_id": "c1", "source_file": "src.txt", "text": "10+2 with Physics and Mathematics. Minimum 50% marks required."}]
        # Very shallow answer
        shallow_answer = "BTech is a 4-year degree."
        
        res = validator.validate_and_repair(
            q_id="Q001",
            query="What are the minimum academic qualifications for BTech CSE?",
            initial_answer=shallow_answer,
            retrieved_chunks=chunks,
            citations=["cit1"],
            evidence_text="10+2 with Physics and Mathematics. Minimum 50% marks required.",
            llm_provider=MockLLMProvider(),
        )
        assert res["repair_attempted"] is True
        assert res["was_repaired"] is True
        assert "Additional Specific Conditions" in res["final_answer"]
