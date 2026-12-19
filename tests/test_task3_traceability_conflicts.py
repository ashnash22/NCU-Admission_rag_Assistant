"""
test_task3_traceability_conflicts.py — Traceability and Conflict Preservation Tests.
Verifies that conflicting institutional assertions (e.g. BTech ECE fee in Policy vs Fee Selector)
retain separate identities, distinct source citations, and full provenance.
"""

import json
import pytest
from pathlib import Path
from scripts.task3.config import CHILD_CHUNKS_FILE, PARENT_CHUNKS_FILE
from scripts.task3.eligibility_policy import investigate_btech_ece_fee


@pytest.fixture
def actual_child_chunks():
    assert CHILD_CHUNKS_FILE.exists(), f"Missing child chunks file at {CHILD_CHUNKS_FILE}"
    with open(CHILD_CHUNKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def actual_parent_chunks():
    assert PARENT_CHUNKS_FILE.exists(), f"Missing parent chunks file at {PARENT_CHUNKS_FILE}"
    with open(PARENT_CHUNKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def test_btech_ece_fee_discrepancy_preservation(actual_child_chunks):
    """
    Verifies that distinct official fee assertions for BTech ECE
    (Policy assertion ₹2,42,000 vs Fee Selector assertion ₹4,12,000)
    remain preserved as separate, unmerged child chunks with provenance intact.
    """
    audit = investigate_btech_ece_fee(actual_child_chunks)
    assert audit["finding"] == "DIVERGENT_OFFICIAL_ASSERTIONS_PRESERVED"
    assert audit["assertion_count"] >= 2

    # Check for policy assertion (₹2,42,000)
    policy_chunks = [
        ch for ch in actual_child_chunks
        if "source_policy_soet.txt" in ch.get("source_file", "") and "2,42,000" in ch.get("text", "")
    ]
    assert len(policy_chunks) >= 1, "Missing BTech ECE Policy assertion chunk (₹2,42,000)"

    # Check for fee selector / detailed PDF assertion (₹4,12,000)
    fee_chunks = [
        ch for ch in actual_child_chunks
        if ("source_fee_structure_main.txt" in ch.get("source_file", "") or "source_fee_pdf_soet.txt" in ch.get("source_file", ""))
        and ("4,12,000" in ch.get("text", "") or "3,29,600" in ch.get("text", ""))
    ]
    assert len(fee_chunks) >= 1, "Missing BTech ECE Fee Selector assertion chunk (₹4,12,000)"

    # Ensure chunk IDs are completely distinct
    policy_ids = {ch["chunk_id"] for ch in policy_chunks}
    fee_ids = {ch["chunk_id"] for ch in fee_chunks}
    assert policy_ids.isdisjoint(fee_ids), "Policy and Fee chunks must have distinct chunk IDs"


def test_child_parent_referential_integrity(actual_child_chunks, actual_parent_chunks):
    """Every child chunk must refer to a valid, existing parent chunk in parent_chunks.json."""
    parent_ids = {p["chunk_id"] for p in actual_parent_chunks}
    for ch in actual_child_chunks:
        parent_ref = ch.get("parent_chunk_id")
        assert parent_ref in parent_ids, (
            f"Child chunk '{ch.get('chunk_id')}' points to non-existent parent '{parent_ref}'"
        )

