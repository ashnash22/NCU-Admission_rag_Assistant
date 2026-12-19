"""
test_ground_truth_isolation.py — Automated Unit Tests for Ground-Truth Segregation.

Verifies:
- Strict isolation of expected answers and evaluation criteria from questions_130.json.
- Full presence of oracle fields in ground_truth_130.json.
- Cross-referencing consistency between both files.
"""

import json
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
QUESTIONS_FILE = PROJECT_ROOT / "data" / "task8" / "questions_130.json"
GROUND_TRUTH_FILE = PROJECT_ROOT / "data" / "task8" / "ground_truth_130.json"


@pytest.fixture(scope="module")
def questions():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def ground_truth():
    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


class TestGroundTruthIsolation:

    def test_strict_isolation_in_questions_file(self, questions):
        forbidden_keys = {
            "expected_answer", "key_facts", "should_abstain",
            "is_conflict", "supporting_sources", "notes",
            "ground_truth", "oracle", "evaluation_criteria"
        }
        for q in questions:
            intersect = set(q.keys()).intersection(forbidden_keys)
            assert not intersect, f"Ground truth leakage in questions_130.json for {q.get('id')}: leaked keys {intersect}"

    def test_ground_truth_oracle_completeness(self, ground_truth):
        assert len(ground_truth) == 130
        required_oracle_keys = {
            "id", "query", "expected_answer", "key_facts",
            "should_abstain", "is_conflict", "supporting_sources"
        }
        for gt in ground_truth:
            assert required_oracle_keys.issubset(gt.keys()), f"Ground truth {gt.get('id')} missing oracle keys"
            assert isinstance(gt["key_facts"], list), f"key_facts must be list in {gt.get('id')}"
            assert isinstance(gt["should_abstain"], bool)
            assert isinstance(gt["is_conflict"], bool)
            assert len(gt["expected_answer"].strip()) >= 20

    def test_id_alignment_between_files(self, questions, ground_truth):
        q_ids = [q["id"] for q in questions]
        gt_ids = [gt["id"] for gt in ground_truth]
        assert q_ids == gt_ids, "Question IDs between questions_130.json and ground_truth_130.json do not match exactly"
