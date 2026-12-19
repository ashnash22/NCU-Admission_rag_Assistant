"""
test_task3_eligibility.py — Unit and property tests for Index Eligibility Policy.
Validates explicit exclusion criteria for duplicate fragments, headings, and delimiters
while ensuring substantive content is retained and archives remain unmutated.
"""

import pytest
from scripts.task3.eligibility_policy import IndexEligibilityPolicy


@pytest.fixture
def policy():
    return IndexEligibilityPolicy()


def test_duplicate_flag_exclusion(policy):
    """Chunks flagged as duplicate during chunking audit must be excluded."""
    chunk = {
        "chunk_id": "chunk_som_01",
        "duplicate_flag": True,
        "token_count": 20,
        "text": "For BBA General at The NorthCap University (academic year 2026-27):\n========================================",
    }
    is_eligible, rule, reason = policy.evaluate_chunk(chunk)
    assert not is_eligible
    assert rule == "EXACT_DUPLICATE_FLAG"


def test_delimiter_only_exclusion(policy):
    """Horizontal rule delimiters without body text must be excluded."""
    chunk = {
        "chunk_id": "chunk_som_02",
        "duplicate_flag": False,
        "token_count": 20,
        "text": "For BBA General at The NorthCap University (academic year 2026-27):\n========================================",
    }
    is_eligible, rule, reason = policy.evaluate_chunk(chunk)
    assert not is_eligible
    assert rule == "DELIMITER_ONLY"


def test_heading_only_exclusion(policy):
    """Section titles without body text or tables must be excluded."""
    chunk = {
        "chunk_id": "chunk_schol_01",
        "duplicate_flag": False,
        "token_count": 35,
        "text": "For University Wide at The NorthCap University (academic year 2026-27):\n# SECTION 2: SCHOLARSHIPS FOR UNDERGRADUATE STUDENTS",
    }
    is_eligible, rule, reason = policy.evaluate_chunk(chunk)
    assert not is_eligible
    assert rule == "HEADING_ONLY"


def test_table_header_only_exclusion(policy):
    """Markdown table header with no data rows must be excluded."""
    chunk = {
        "chunk_id": "chunk_tbl_01",
        "duplicate_flag": False,
        "token_count": 53,
        "text": (
            "For School of Management at The NorthCap University (academic year 2026-27):\n"
            "| S. No. | Programme & Specialisations | Intake | Minimum Eligibility Criteria to Apply |\n"
            "|---|---|---|---|"
        ),
    }
    is_eligible, rule, reason = policy.evaluate_chunk(chunk)
    assert not is_eligible
    assert rule == "TABLE_HEADER_ONLY"


def test_substantive_short_chunk_retention(policy):
    """Short chunks containing substantive facts (URLs, dates, helpline) must remain ELIGIBLE."""
    chunk = {
        "chunk_id": "chunk_fee_url_01",
        "duplicate_flag": False,
        "token_count": 68,
        "text": (
            "At The NorthCap University (academic year 2026-27):\n"
            "### 9.1 School of Engineering and Technology\n"
            "- The detailed fee structure PDF for the School of Engineering and Technology is available at "
            "https://www.ncuindia.edu/wp-content/uploads/2026/05/fees-structure-for-SOET.pdf."
        ),
    }
    is_eligible, rule, reason = policy.evaluate_chunk(chunk)
    assert is_eligible
    assert rule == "ELIGIBLE"


def test_policy_immutability(policy):
    """Policy evaluation must not mutate original chunk dictionary."""
    orig = {
        "chunk_id": "chunk_test_immut",
        "text": "For BTech CSE at The NorthCap University (academic year 2026-27):\nEligibility is 50% in 10+2.",
        "duplicate_flag": False,
        "token_count": 85,
    }
    orig_keys = set(orig.keys())
    res = policy.process_all([orig])
    assert len(res["eligible_chunks"]) == 1
    # Original dict keys unchanged
    assert set(orig.keys()) == orig_keys

