"""
test_task3_metadata_payload.py — Regression Tests for Metadata Mapping Layer & Payload Schema.
Verifies the 10 core requirements:
1. 'section' mapped to 'source_section'
2. 'page' mapped to 'source_page'
3. Missing/empty section handled correctly
4. Missing page handled correctly (web sources mapped to None)
5. Null metadata handled correctly without fabrication
6. Existing metadata preserved
7. Required metadata still strictly validated
8. Payload generation produces expected Qdrant schema
9. All generated payloads have valid source references
10. No metadata is invented (page numbers not fabricated)
"""

import pytest
from scripts.task3.metadata_payload import (
    create_metadata_payload,
    map_source_page,
    map_school_name,
    STRICT_MANDATORY_FIELDS,
)
from scripts.task3.vector_validator import validate_vector_integrity
import numpy as np


@pytest.fixture
def sample_task2_pdf_chunk():
    """Simulates a validated Task 2 chunk from a paginated PDF source."""
    return {
        "chunk_id": "chunk_policy_law_p01_0000",
        "parent_chunk_id": "parent_law_p01",
        "record_id": "rec_law_01",
        "document_id": "doc_law_01",
        "category": "ADMISSION_POLICIES",
        "university": "The NorthCap University",
        "school": "School of Law",
        "programme": "BBA-LL.B (Hons)",
        "original_programme_name": "BBA-LL.B (Hons)",
        "academic_year": "2026-27",
        "source_file": "source_policy_law.txt",
        "section": "Seat Intake",  # Task 2 naming
        "page": 1,                # Task 2 naming
        "content_type": "policy_seat_intake",
        "provenance": "extracted_text",
        "validation_status": "validated",
        "chunking_strategy": "policy_semantic",
        "token_count": 350,
        "duplicate_flag": False,
        "index_eligible": True,
        "text": "For BBA-LL.B (Hons) at The NorthCap University: Total seat intake is 120 seats.",
        "attributes": {"intake": 120},
        "entrance_examinations": ["CLAT", "CUET-UG"],
    }


@pytest.fixture
def sample_task2_web_chunk():
    """Simulates a validated Task 2 chunk from an unpaginated web/HTML source."""
    return {
        "chunk_id": "chunk_eligibility_main_001_0000",
        "parent_chunk_id": "parent_eligibility_001",
        "record_id": "rec_elig_01",
        "document_id": "doc_elig_01",
        "category": "ELIGIBILITY",
        "university": "The NorthCap University",
        "school": "School of Engineering and Technology",
        "programme": "BTech CSE",
        "academic_year": "2026-27",
        "source_file": "source_eligibility_main.txt",
        "section": "BTech Computer Science and Engineering",
        "page": None,  # Genuinely unpaginated web source
        "content_type": "eligibility_criteria",
        "provenance": "html_table",
        "validation_status": "validated",
        "chunking_strategy": "semantic",
        "token_count": 180,
        "duplicate_flag": False,
        "index_eligible": True,
        "text": "Eligibility for BTech CSE: 50% in 10+2 with Physics and Mathematics.",
    }


def test_1_section_mapped_to_source_section(sample_task2_pdf_chunk):
    """Task 2 'section' must map to 'source_section'."""
    payload = create_metadata_payload(sample_task2_pdf_chunk)
    assert payload["source_section"] == "Seat Intake"
    # Legacy field preserved
    assert payload["section"] == "Seat Intake"


def test_2_page_mapped_to_source_page(sample_task2_pdf_chunk):
    """Task 2 'page' integer must map to 'source_page' integer."""
    payload = create_metadata_payload(sample_task2_pdf_chunk)
    assert payload["source_page"] == 1
    assert isinstance(payload["source_page"], int)
    # Legacy field preserved
    assert payload["page"] == 1


def test_3_missing_section_handled_correctly():
    """Chunk with empty section must fail strict integrity validation."""
    invalid_chunk = {
        "chunk_id": "chunk_invalid_01",
        "parent_chunk_id": "parent_01",
        "record_id": "rec_01",
        "document_id": "doc_01",
        "category": "ELIGIBILITY",
        "university": "The NorthCap University",
        "school": "SOET",
        "programme": "BTech CSE",
        "academic_year": "2026-27",
        "source_file": "source_cse.txt",
        "section": "",  # Empty section
        "page": 1,
        "content_type": "text",
        "provenance": "extracted",
        "validation_status": "validated",
        "chunking_strategy": "semantic",
        "token_count": 120,
        "duplicate_flag": False,
        "index_eligible": True,
        "text": "Some text content here.",
    }
    vectors = np.ones((1, 1024), dtype=np.float32)
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    res = validate_vector_integrity(vectors, [invalid_chunk], [{"chunk_id": "parent_01"}])
    assert not res["is_valid"]
    assert any("source_section" in e for e in res["errors"])


def test_4_missing_page_handled_correctly(sample_task2_web_chunk):
    """Web HTML source with page=None must map to source_page=None without error."""
    payload = create_metadata_payload(sample_task2_web_chunk)
    assert payload["source_page"] is None
    assert payload["page"] is None


def test_5_null_metadata_handled_correctly(sample_task2_web_chunk):
    """Genuinely null metadata (web page number) must pass vector integrity validation."""
    vectors = np.ones((1, 1024), dtype=np.float32)
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    res = validate_vector_integrity(vectors, [sample_task2_web_chunk], [{"chunk_id": "parent_eligibility_001"}])
    assert res["is_valid"]
    assert res["error_count"] == 0
    assert res["validated_payloads"][0]["source_page"] is None


def test_6_existing_metadata_preserved(sample_task2_pdf_chunk):
    """All auxiliary metadata (attributes, entrance exams, original names) must be preserved."""
    payload = create_metadata_payload(sample_task2_pdf_chunk)
    assert payload["attributes"] == {"intake": 120}
    assert payload["entrance_examinations"] == ["CLAT", "CUET-UG"]
    assert payload["original_programme_name"] == "BBA-LL.B (Hons)"


def test_7_required_metadata_still_validated(sample_task2_pdf_chunk):
    """Strict mandatory fields cannot be missing or empty."""
    for field in ["chunk_id", "category", "programme", "academic_year", "source_file", "text"]:
        corrupted = dict(sample_task2_pdf_chunk)
        corrupted[field] = ""
        vectors = np.ones((1, 1024), dtype=np.float32)
        vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        res = validate_vector_integrity(vectors, [corrupted], [{"chunk_id": "parent_law_p01"}])
        assert not res["is_valid"]
        assert any(field in e for e in res["errors"])


def test_8_payload_generation_produces_expected_schema(sample_task2_pdf_chunk):
    """Generated payload contains all required Qdrant schema fields."""
    payload = create_metadata_payload(sample_task2_pdf_chunk)
    for field in STRICT_MANDATORY_FIELDS:
        assert field in payload
        assert payload[field] is not None
        assert payload[field] != ""


def test_9_all_payloads_have_valid_source_references(sample_task2_pdf_chunk, sample_task2_web_chunk):
    """Source file and section references must be non-empty strings."""
    for ch in [sample_task2_pdf_chunk, sample_task2_web_chunk]:
        payload = create_metadata_payload(ch)
        assert isinstance(payload["source_file"], str) and len(payload["source_file"]) > 0
        assert isinstance(payload["source_section"], str) and len(payload["source_section"]) > 0


def test_10_no_metadata_is_invented(sample_task2_web_chunk):
    """Page number must NOT be fabricated as 1 when source is unpaginated."""
    payload = create_metadata_payload(sample_task2_web_chunk)
    assert payload["source_page"] is not 1
    assert payload["source_page"] is None


def test_11_empty_school_mapped_to_university_wide():
    """Chunks with empty school (such as selector index chunks) map to 'University Wide'."""
    selector_chunk = {
        "chunk_id": "chunk_fee_selector_031",
        "parent_chunk_id": "parent_fee_031",
        "record_id": "rec_fee_031",
        "document_id": "doc_fee_031",
        "category": "FEE_STRUCTURE",
        "university": "The NorthCap University",
        "school": "",  # Empty in raw chunk
        "programme": "Multiple / General",
        "academic_year": "2026-27",
        "source_file": "source_fee_structure_main.txt",
        "section": "9.1 School of Engineering and Technology",
        "page": None,
        "content_type": "fee_selector",
        "provenance": "html_table",
        "validation_status": "validated",
        "chunking_strategy": "table",
        "token_count": 68,
        "duplicate_flag": False,
        "index_eligible": True,
        "text": "Link to SOET fee structure PDF.",
    }
    payload = create_metadata_payload(selector_chunk)
    assert payload["school"] == "University Wide"

