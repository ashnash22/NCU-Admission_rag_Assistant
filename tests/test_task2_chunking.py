"""
test_task2_chunking.py — Unit and integration tests for Task 2 chunking engine.
Includes regression test suite for type-safe metadata normalization.
"""

import pytest
from pathlib import Path

from scripts.task2.load_dataset import load_dataset
from scripts.task2.semantic_chunker import SemanticChunker, count_tokens
from scripts.task2.table_chunker import TableChunker
from scripts.task2.chunking_engine import ChunkingEngine
from scripts.task2.metadata_enrichment import (
    resolve_programme,
    build_context_prefix,
    enrich_chunk_metadata,
    safe_str,
    safe_list,
    is_general_or_multiple,
    format_programme_for_display,
)

BASE_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(BASE_DIR, strict=False)


def test_semantic_chunker_basic():
    chunker = SemanticChunker(preferred_min=50, preferred_max=100, hard_max=150)
    text = (
        "The NorthCap University offers high-quality engineering degrees. "
        "The School of Engineering and Technology provides cutting-edge education. "
        "Students can choose from Computer Science, AI, and Electronics. "
        "State-of-the-art laboratories are available for all enrolled students. "
        "Scholarships are awarded based on academic merit and test performance."
    )
    chunks = chunker.chunk_text(text, context_prefix="Note:")
    assert len(chunks) >= 1
    for ch in chunks:
        assert "text" in ch
        assert ch["token_count"] > 0
        assert "Note:" in ch["text"]


def test_table_chunker_preserves_headers():
    table_text = (
        "Programme Fee Schedule\n"
        "| Programme | Annual Fee | Tuition |\n"
        "| :--- | :--- | :--- |\n"
        "| BTech CSE | ₹3,27,500 | ₹1,50,000 |\n"
        "| BCA | ₹1,65,000 | ₹80,000 |\n"
        "| MCA | ₹1,90,500 | ₹95,000 |\n"
    )
    chunker = TableChunker(preferred_min=10, preferred_max=30, hard_max=50)
    chunks = chunker.chunk_text(table_text)
    assert len(chunks) >= 1
    for ch in chunks:
        if "|" in ch["text"]:
            assert "| Programme | Annual Fee | Tuition |" in ch["text"]


def test_chunking_engine_coverage(dataset):
    records = dataset["records"]
    aliases = dataset["programme_aliases"]

    # Test batch through ChunkingEngine
    sample_records = records[:10]
    engine = ChunkingEngine()
    result = engine.process_records(sample_records, aliases)

    assert len(result["parent_chunks"]) == len(sample_records)
    assert len(result["child_chunks"]) >= len(sample_records)
    assert len(result["source_to_chunk_mapping"]) == len(sample_records)

    for rec in sample_records:
        doc_id = rec["document_id"]
        assert doc_id in result["source_to_chunk_mapping"]
        assert len(result["source_to_chunk_mapping"][doc_id]) >= 1


# ---------------------------------------------------------------------------
# Regression tests for type-safe metadata normalization
# ---------------------------------------------------------------------------

SAMPLE_ALIASES = {
    "BTech CSE": ["B Tech CSE", "B.Tech CSE", "B.Tech Computer Science and Engineering"],
    "BTech ECE": ["B Tech ECE", "B.Tech ECE"],
    "BTech Robotics & AI": ["B.Tech Robotics and AI", "Robotics & AI"],
}


def test_regression_programme_as_string():
    """1. Programme represented as a standard string."""
    # Canonical string should resolve to itself (not list of aliases)
    res = resolve_programme("BTech CSE", SAMPLE_ALIASES)
    assert isinstance(res, str)
    assert res == "BTech CSE"

    # Alias string should resolve to canonical string
    res_alias = resolve_programme("B.Tech CSE", SAMPLE_ALIASES)
    assert isinstance(res_alias, str)
    assert res_alias == "BTech CSE"

    record = {"programme": "BTech CSE", "university": "NCU", "academic_year": "2026-27"}
    prefix = build_context_prefix(record, SAMPLE_ALIASES)
    assert "For BTech CSE at NCU" in prefix


def test_regression_programme_as_list_of_strings():
    """2. Programme represented as a list of strings."""
    raw_list = ["B.Tech CSE", "B.Tech ECE"]
    res = resolve_programme(raw_list, SAMPLE_ALIASES)
    assert isinstance(res, list)
    assert res == ["BTech CSE", "BTech ECE"]

    record = {"programme": raw_list, "university": "NCU", "academic_year": "2026-27"}
    prefix = build_context_prefix(record, SAMPLE_ALIASES)
    assert "For BTech CSE, BTech ECE at NCU" in prefix

    meta = enrich_chunk_metadata(
        chunk={"text": "sample text", "token_count": 10},
        record=record,
        chunk_id="chk_001",
        parent_chunk_id=None,
        programme_aliases=SAMPLE_ALIASES,
        chunking_strategy="semantic",
        total_chunks_for_record=1,
    )
    assert meta["programme"] == ["BTech CSE", "BTech ECE"]
    assert meta["original_programme_name"] == raw_list


def test_regression_programme_as_empty_list():
    """3. Programme represented as an empty list."""
    res = resolve_programme([], SAMPLE_ALIASES)
    assert res == []

    record = {"programme": [], "school": "SOET", "university": "NCU"}
    prefix = build_context_prefix(record, SAMPLE_ALIASES)
    assert "For SOET at NCU" in prefix


def test_regression_programme_as_null():
    """4. Programme represented as null (None)."""
    res = resolve_programme(None, SAMPLE_ALIASES)
    assert res is None

    record = {"programme": None, "school": "SOET", "university": "NCU"}
    prefix = build_context_prefix(record, SAMPLE_ALIASES)
    assert "For SOET at NCU" in prefix


def test_regression_programme_as_empty_string():
    """5. Programme represented as an empty string or whitespace."""
    res = resolve_programme("   ", SAMPLE_ALIASES)
    assert res == ""

    record = {"programme": "", "school": "SOET", "university": "NCU"}
    prefix = build_context_prefix(record, SAMPLE_ALIASES)
    assert "For SOET at NCU" in prefix


def test_regression_programme_containing_multiple_general():
    """6. Programme containing 'Multiple / General' or 'General'."""
    assert is_general_or_multiple("Multiple / General") is True
    assert is_general_or_multiple("General") is True
    assert is_general_or_multiple(["Multiple / General"]) is True

    record = {"programme": "Multiple / General", "school": "SOET", "university": "NCU"}
    prefix = build_context_prefix(record, SAMPLE_ALIASES)
    assert "For SOET at NCU" in prefix

    # If school is also general, falls back to university
    record2 = {"programme": "Multiple / General", "school": "Multiple / General", "university": "NCU"}
    prefix2 = build_context_prefix(record2, SAMPLE_ALIASES)
    assert prefix2.startswith("At NCU")


def test_regression_programme_containing_multiple_valid_programmes():
    """7. Programme containing multiple valid programme names."""
    raw = ["BTech CSE", "BTech Robotics & AI"]
    res = resolve_programme(raw, SAMPLE_ALIASES)
    assert isinstance(res, list)
    assert len(res) == 2
    assert "BTech CSE" in res
    assert "BTech Robotics & AI" in res

    record = {"programme": raw, "university": "NCU"}
    prefix = build_context_prefix(record, SAMPLE_ALIASES)
    assert "For BTech CSE, BTech Robotics & AI at NCU" in prefix


def test_regression_unexpected_json_values():
    """8. Unexpected JSON-compatible values (scalar integers, booleans, floats, etc.)."""
    assert resolve_programme(12345, SAMPLE_ALIASES) == "12345"
    assert resolve_programme(True, SAMPLE_ALIASES) == "True"

    record = {"programme": 12345, "university": "NCU"}
    prefix = build_context_prefix(record, SAMPLE_ALIASES)
    assert "For 12345 at NCU" in prefix
