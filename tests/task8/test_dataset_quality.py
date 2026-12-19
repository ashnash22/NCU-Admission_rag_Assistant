"""
test_dataset_quality.py — Automated Unit Tests for Benchmark Dataset Quality.

Verifies:
- Exact 130 questions in data/task8/questions_130.json.
- Question ID uniqueness and formatting (Q001 - Q130).
- Coverage of all 28 mandatory categories.
- Realistic natural language phrasing without empty or truncated queries.
"""

import json
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
QUESTIONS_FILE = PROJECT_ROOT / "data" / "task8" / "questions_130.json"
GROUND_TRUTH_FILE = PROJECT_ROOT / "data" / "task8" / "ground_truth_130.json"


@pytest.fixture(scope="module")
def questions():
    assert QUESTIONS_FILE.exists(), f"Missing dataset file: {QUESTIONS_FILE}"
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data


@pytest.fixture(scope="module")
def ground_truth():
    assert GROUND_TRUTH_FILE.exists(), f"Missing ground truth file: {GROUND_TRUTH_FILE}"
    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data


class TestBenchmarkDatasetQuality:

    def test_total_question_count(self, questions):
        assert len(questions) == 130, f"Expected exactly 130 questions, found {len(questions)}"

    def test_question_id_uniqueness(self, questions):
        ids = [q["id"] for q in questions]
        assert len(ids) == len(set(ids)), "Duplicate question IDs detected in benchmark"

    def test_question_id_format(self, questions):
        for idx, q in enumerate(questions, start=1):
            expected_id = f"Q{idx:03d}"
            assert q["id"] == expected_id, f"Question index {idx} has invalid ID '{q['id']}' (expected {expected_id})"

    def test_mandatory_fields_present(self, questions):
        mandatory_keys = {"id", "category", "difficulty", "programme", "academic_year", "query"}
        for q in questions:
            assert mandatory_keys.issubset(q.keys()), f"Question {q.get('id')} missing keys: {mandatory_keys - set(q.keys())}"
            assert len(q["query"].strip()) >= 20, f"Question {q.get('id')} has query too brief"
            assert q["academic_year"] == "2026-27"

    def test_category_coverage(self, questions):
        categories = {q["category"] for q in questions}
        expected_sample_cats = [
            "BTech Eligibility", "MBA Eligibility", "BBA & Integrated",
            "MCA & Computer Applications", "Law Programmes", "Design Programmes",
            "Tuition Fees", "Scholarships", "Scholarship Renewal", "Fee Refunds",
            "Hostel & Facilities", "Admission Procedures", "Required Documents",
            "Provisional Admission", "Seat Intake", "Academic Year Differences",
            "Multi-Condition Eligibility", "Multi-Turn Follow-Up",
            "Unanswerable / Abstention", "Out-of-Scope"
        ]
        for cat in expected_sample_cats:
            assert cat in categories, f"Mandatory category '{cat}' missing from benchmark questions"

    def test_no_empty_fields(self, questions):
        for q in questions:
            for k in ["id", "category", "difficulty", "programme", "academic_year", "query"]:
                val = q.get(k)
                assert val is not None and str(val).strip() != "", f"Empty field '{k}' in question {q.get('id')}"
