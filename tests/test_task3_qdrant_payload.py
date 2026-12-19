"""
test_task3_qdrant_payload.py — Qdrant Payload Construction and Idempotency Tests.
"""

import pytest
from scripts.task3.qdrant_indexer import build_chunk_payload
from scripts.task3.vector_validator import get_deterministic_point_id
from scripts.task3.config import MANDATORY_PAYLOAD_FIELDS


def test_build_chunk_payload_preserves_mandatory_fields():
    """All mandatory metadata fields must be present in the constructed Qdrant payload."""
    sample_chunk = {
        "chunk_id": "chunk_policy_law_0001",
        "parent_chunk_id": "parent_law_0001",
        "record_id": "rec_law_01",
        "document_id": "doc_law_01",
        "category": "ADMISSION_POLICIES",
        "university": "The NorthCap University",
        "school": "School of Law",
        "programme": "BBA-LL.B (Hons)",
        "academic_year": "2026-27",
        "source_file": "source_policy_law.txt",
        "section": "Seat Intake",
        "page": 1,
        "content_type": "policy_seat_intake",
        "provenance": "extracted_text",
        "validation_status": "validated",
        "chunking_strategy": "policy_semantic",
        "token_count": 350,
        "duplicate_flag": False,
        "index_eligible": True,
        "text": "Total intake for BBA-LL.B is 120 seats.",
        # Auxiliary
        "entrance_examinations": ["CLAT", "CUET-UG"],
        "attributes": {"intake": 120},
    }

    payload = build_chunk_payload(sample_chunk)

    for field in MANDATORY_PAYLOAD_FIELDS:
        assert field in payload, f"Missing mandatory field '{field}' in payload."
        assert payload[field] is not None

    # Verify source_section and source_page mapping
    assert payload["source_section"] == "Seat Intake"
    assert payload["source_page"] == 1
    assert payload["entrance_examinations"] == ["CLAT", "CUET-UG"]
    assert payload["attributes"] == {"intake": 120}


def test_build_chunk_payload_handles_web_chunk():
    """Web source chunks without physical page numbers retain source_page as None."""
    web_chunk = {
        "chunk_id": "chunk_web_0001",
        "parent_chunk_id": "parent_web_0001",
        "record_id": "rec_web_01",
        "document_id": "doc_web_01",
        "category": "FEE_STRUCTURE",
        "university": "The NorthCap University",
        "school": "University Wide",
        "programme": "Multiple / General",
        "academic_year": "2026-27",
        "source_file": "source_fee_structure_main.txt",
        "section": "Fee Selector",
        "page": None,
        "content_type": "fee_selector",
        "provenance": "html_table",
        "validation_status": "validated",
        "chunking_strategy": "table",
        "token_count": 150,
        "duplicate_flag": False,
        "index_eligible": True,
        "text": "NCU fee structure summary table.",
    }
    payload = build_chunk_payload(web_chunk)
    assert payload["source_section"] == "Fee Selector"
    assert payload["source_page"] is None
    assert payload["school"] == "University Wide"


def test_idempotent_point_id_generation():
    """Same chunk_id across multiple invocations must yield identical point IDs."""
    chunk_ids = [f"chunk_sample_{i:04d}" for i in range(100)]
    ids_run1 = [get_deterministic_point_id(cid) for cid in chunk_ids]
    ids_run2 = [get_deterministic_point_id(cid) for cid in chunk_ids]

    assert ids_run1 == ids_run2
    assert len(set(ids_run1)) == 100  # Strictly unique

