"""
test_task3_embedding_config.py — Configuration, Cache Consistency, and Hardware Detection Tests.
"""

import pytest
from pathlib import Path
from scripts.task3.config import (
    EMBEDDING_MODEL_NAME,
    EMBEDDING_DIMENSION,
    DISTANCE_METRIC,
    COLLECTION_NAME,
    MANDATORY_PAYLOAD_FIELDS,
    PAYLOAD_INDEX_FIELDS,
    SMOKE_TEST_QUERIES,
)
from scripts.task3.embedding_generator import (
    compute_dataset_hash,
    compute_cache_key,
)
from scripts.task3.preflight import detect_hardware


def test_central_config_constants():
    """Verifies baseline configuration invariants."""
    assert EMBEDDING_MODEL_NAME == "BAAI/bge-m3"
    assert EMBEDDING_DIMENSION == 1024
    assert DISTANCE_METRIC.lower() == "cosine"
    assert COLLECTION_NAME == "ncu_admission_knowledge"
    assert len(SMOKE_TEST_QUERIES) == 7


def test_mandatory_payload_fields_inventory():
    """Mandatory fields required by Task 3 prompt must all be present."""
    required = {
        "chunk_id",
        "parent_chunk_id",
        "record_id",
        "document_id",
        "category",
        "university",
        "school",
        "programme",
        "academic_year",
        "source_file",
        "source_section",
        "source_page",
        "content_type",
        "provenance",
        "validation_status",
        "chunking_strategy",
        "token_count",
        "duplicate_flag",
        "index_eligible",
        "text",
    }
    assert required.issubset(set(MANDATORY_PAYLOAD_FIELDS))


def test_payload_index_fields_inventory():
    """Payload index fields must cover key structured filters."""
    expected_indexed = {"category", "programme", "school", "academic_year", "content_type"}
    assert expected_indexed.issubset(set(PAYLOAD_INDEX_FIELDS))


def test_cache_key_determinism():
    """Cache key must be deterministic for identical inputs."""
    chunks = [
        {"chunk_id": "c1", "text": "Text 1"},
        {"chunk_id": "c2", "text": "Text 2"},
    ]
    hash1 = compute_dataset_hash(chunks)
    hash2 = compute_dataset_hash(chunks)
    assert hash1 == hash2

    key1 = compute_cache_key(hash1, "BAAI/bge-m3", "main", 1024)
    key2 = compute_cache_key(hash2, "BAAI/bge-m3", "main", 1024)
    assert key1 == key2


def test_cache_invalidation_on_change():
    """Cache key must change when model, dimension, or dataset text changes."""
    chunks = [{"chunk_id": "c1", "text": "Original text"}]
    h1 = compute_dataset_hash(chunks)
    k1 = compute_cache_key(h1, "BAAI/bge-m3", "main", 1024)

    # Change text
    chunks_modified = [{"chunk_id": "c1", "text": "Modified text"}]
    h2 = compute_dataset_hash(chunks_modified)
    k2 = compute_cache_key(h2, "BAAI/bge-m3", "main", 1024)
    assert k1 != k2

    # Change model name
    k3 = compute_cache_key(h1, "BAAI/bge-large-en", "main", 1024)
    assert k1 != k3

    # Change dimension
    k4 = compute_cache_key(h1, "BAAI/bge-m3", "main", 768)
    assert k1 != k4


def test_hardware_detection():
    """Hardware detector must return valid device descriptor dictionary."""
    hw = detect_hardware()
    assert "device" in hw
    assert hw["device"] in ("cuda", "cpu")
    assert "device_name" in hw
    assert isinstance(hw["recommended_batch_size"], int)
    assert hw["recommended_batch_size"] > 0

