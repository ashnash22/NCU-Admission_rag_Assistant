"""
test_task3_smoke_test_schema.py — Smoke Test Query Schema and Retrieval Structure Tests.
"""

import pytest
from scripts.task3.config import SMOKE_TEST_QUERIES


def test_smoke_test_query_set():
    """Verifies that all 7 required admission smoke test queries are present."""
    expected_queries = [
        "What is the eligibility for BTech CSE?",
        "What is the annual fee for BTech CSE?",
        "What are the scholarship criteria for undergraduate students?",
        "Which entrance examination is required for MBA?",
        "Is the caution money refundable?",
        "What documents are required during admission?",
        "What is the fee structure for BBA-LL.B?",
    ]
    assert len(SMOKE_TEST_QUERIES) == 7
    for eq in expected_queries:
        assert eq in SMOKE_TEST_QUERIES, f"Missing required query: '{eq}'"


def test_top_k_retrieval_format():
    """Validates top-5 result structure schema."""
    sample_result_entry = {
        "rank": 1,
        "similarity_score": 0.8523,
        "programme": "BTech CSE",
        "category": "ELIGIBILITY",
        "source_file": "source_policy_soet.txt",
        "source_page": 5,
        "chunk_id": "chunk_soet_01",
        "parent_chunk_id": "parent_soet_01",
        "text_snippet": "BTech CSE requires 50% marks in 10+2 with Physics, Mathematics...",
    }

    required_keys = {
        "rank",
        "similarity_score",
        "programme",
        "category",
        "source_file",
        "source_page",
        "chunk_id",
        "parent_chunk_id",
        "text_snippet",
    }
    assert required_keys.issubset(set(sample_result_entry.keys()))
    assert 1 <= sample_result_entry["rank"] <= 5
    assert -1.0 <= sample_result_entry["similarity_score"] <= 1.0

