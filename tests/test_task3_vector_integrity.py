"""
test_task3_vector_integrity.py — Vector Validation and Integrity Safeguards Tests.
"""

import numpy as np
import pytest
from scripts.task3.vector_validator import (
    validate_vector_integrity,
    get_deterministic_point_id,
)
from scripts.task3.config import EMBEDDING_DIMENSION


@pytest.fixture
def valid_parent_chunks():
    return [
        {"chunk_id": "parent_01"},
        {"chunk_id": "parent_02"},
    ]


@pytest.fixture
def valid_eligible_chunks():
    return [
        {
            "chunk_id": "chunk_01",
            "parent_chunk_id": "parent_01",
            "record_id": "rec_01",
            "document_id": "doc_01",
            "category": "ELIGIBILITY",
            "university": "The NorthCap University",
            "school": "SOET",
            "programme": "BTech CSE",
            "academic_year": "2026-27",
            "source_file": "source_cse.txt",
            "source_section": "Eligibility",
            "source_page": 1,
            "content_type": "text",
            "provenance": "extracted",
            "validation_status": "validated",
            "chunking_strategy": "semantic",
            "token_count": 120,
            "duplicate_flag": False,
            "index_eligible": True,
            "text": "BTech CSE Eligibility is 50% in 10+2.",
        },
        {
            "chunk_id": "chunk_02",
            "parent_chunk_id": "parent_02",
            "record_id": "rec_02",
            "document_id": "doc_02",
            "category": "FEE_STRUCTURE",
            "university": "The NorthCap University",
            "school": "SOET",
            "programme": "BTech ECE",
            "academic_year": "2026-27",
            "source_file": "source_ece.txt",
            "source_section": "Fees",
            "source_page": 2,
            "content_type": "table",
            "provenance": "extracted",
            "validation_status": "validated",
            "chunking_strategy": "table",
            "token_count": 180,
            "duplicate_flag": False,
            "index_eligible": True,
            "text": "BTech ECE Annual Fee is INR 4,12,000.",
        },
    ]


def test_vector_integrity_valid_data(valid_eligible_chunks, valid_parent_chunks):
    """Valid normalized vectors and complete payloads must pass validation."""
    N = len(valid_eligible_chunks)
    vectors = np.random.randn(N, EMBEDDING_DIMENSION).astype(np.float32)
    # L2 normalize
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    result = validate_vector_integrity(vectors, valid_eligible_chunks, valid_parent_chunks)
    assert result["is_valid"] is True
    assert result["error_count"] == 0
    assert len(result["point_ids"]) == N


def test_vector_integrity_rejects_nan(valid_eligible_chunks, valid_parent_chunks):
    """Vectors containing NaN values must be rejected."""
    N = len(valid_eligible_chunks)
    vectors = np.random.randn(N, EMBEDDING_DIMENSION).astype(np.float32)
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors[0, 10] = np.nan

    result = validate_vector_integrity(vectors, valid_eligible_chunks, valid_parent_chunks)
    assert result["is_valid"] is False
    assert any("NaN" in e for e in result["errors"])


def test_vector_integrity_rejects_inf(valid_eligible_chunks, valid_parent_chunks):
    """Vectors containing infinite values must be rejected."""
    N = len(valid_eligible_chunks)
    vectors = np.random.randn(N, EMBEDDING_DIMENSION).astype(np.float32)
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors[0, 25] = np.inf

    result = validate_vector_integrity(vectors, valid_eligible_chunks, valid_parent_chunks)
    assert result["is_valid"] is False
    assert any("Inf" in e for e in result["errors"])


def test_vector_integrity_rejects_wrong_dimension(valid_eligible_chunks, valid_parent_chunks):
    """Vectors with dimensions other than 1024 must fail validation."""
    N = len(valid_eligible_chunks)
    vectors = np.random.randn(N, 768).astype(np.float32)

    result = validate_vector_integrity(vectors, valid_eligible_chunks, valid_parent_chunks)
    assert result["is_valid"] is False
    assert any("Shape mismatch" in e for e in result["errors"])


def test_deterministic_uuid_stability():
    """Point IDs must be deterministic UUIDs derived from chunk_id."""
    chunk_id = "chunk_soet_p13_0001"
    pid1 = get_deterministic_point_id(chunk_id)
    pid2 = get_deterministic_point_id(chunk_id)
    assert pid1 == pid2
    assert len(pid1) == 36  # Standard UUID string length
    # Different chunk produces different ID
    assert pid1 != get_deterministic_point_id("chunk_soet_p13_0002")

