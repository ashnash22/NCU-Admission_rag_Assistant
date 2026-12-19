"""
test_evidence_coverage.py — Automated Unit Tests for Phase 2 Evidence Coverage Evaluator.
"""

import pytest
from pathlib import Path
from scripts.task9.evidence_coverage_evaluator import EvidenceCoverageEvaluator


class TestEvidenceCoverage:

    @pytest.fixture
    def evaluator(self, tmp_path):
        gt_file = tmp_path / "gt.json"
        import json
        gt_file.write_text(json.dumps([
            {
                "id": "Q001",
                "key_facts": ["Physics and Mathematics", "50% marks", "3,27,500", "JEE Main"],
                "should_abstain": False,
            },
            {
                "id": "Q126",
                "key_facts": [],
                "should_abstain": True,
            },
        ]), encoding="utf-8")
        return EvidenceCoverageEvaluator(ground_truth_path=gt_file)

    def test_extract_elements_from_evidence(self, evaluator):
        chunks = [
            {
                "chunk_id": "c1",
                "source_file": "source_policy.txt",
                "text": "For BTech CSE, candidates must pass 10+2 with Physics and Mathematics. Minimum 50% aggregate required. Fee is INR 3,27,500. JEE Main accepted. Last date: 30 June.",
            }
        ]
        elements = evaluator.extract_key_elements_from_evidence(chunks)
        types = {e["type"] for e in elements}
        assert "PERCENTAGE" in types
        assert "FEE_AMOUNT" in types
        assert "ENTRANCE_EXAM" in types
        assert "SUBJECT_OR_QUALIFICATION" in types
        assert "DATE_OR_DEADLINE" in types

    def test_evaluate_complete_answer(self, evaluator):
        chunks = [
            {
                "chunk_id": "c1",
                "source_file": "source_policy.txt",
                "text": "10+2 with Physics and Mathematics. Minimum 50% marks. Fee is INR 3,27,500.",
            }
        ]
        answer = "Candidates must have passed 10+2 with Physics and Mathematics, securing minimum 50% marks. The annual fee is INR 3,27,500."
        res = evaluator.evaluate_answer(
            q_id="Q001",
            query="What are the eligibility requirements for BTech CSE?",
            answer=answer,
            retrieved_chunks=chunks,
            citations=["cit1"],
            abstained=False,
        )
        assert res["overall_completeness_score"] >= 0.70
        assert res["important_detail_omission_rate"] <= 0.35

    def test_evaluate_shallow_answer_detects_omissions(self, evaluator):
        chunks = [
            {
                "chunk_id": "c1",
                "source_file": "source_policy.txt",
                "text": "10+2 with Physics and Mathematics compulsory. Minimum 50% marks. Fee INR 3,27,500. JEE Main accepted.",
            }
        ]
        # Shallow answer mentioning only 10+2
        answer = "Candidates must have passed 10+2."
        res = evaluator.evaluate_answer(
            q_id="Q001",
            query="What are the eligibility requirements for BTech CSE?",
            answer=answer,
            retrieved_chunks=chunks,
            citations=["cit1"],
            abstained=False,
        )
        assert res["overall_completeness_score"] < 0.65
        assert len(res["omitted_elements"]) > 0

    def test_abstention_evaluation(self, evaluator):
        res = evaluator.evaluate_answer(
            q_id="Q126",
            query="What is the NEET cutoff?",
            answer="I could not find sufficient verified information...",
            retrieved_chunks=[],
            citations=[],
            abstained=True,
            abstention_reason="Unsupported course NEET",
        )
        assert res["status"] == "CORRECT_ABSTENTION"
        assert res["overall_completeness_score"] == 1.0
