"""
test_task2_integrity.py — Integrity tests for Task 2 chunks.
"""

import json
import pytest
from pathlib import Path

from scripts.task2.load_dataset import load_dataset
from scripts.task2.chunking_engine import ChunkingEngine
from scripts.task2.integrity_validator import IntegrityValidator

BASE_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def processed_engine_results():
    dataset = load_dataset(BASE_DIR, strict=False)
    engine = ChunkingEngine()
    # Run on sample of distinct categories
    records = dataset["records"]
    aliases = dataset["programme_aliases"]

    categories = {"FEE_STRUCTURE", "SCHOLARSHIPS", "ELIGIBILITY", "ADMISSION_POLICIES"}
    sampled = []
    for cat in categories:
        sampled.extend([r for r in records if r.get("category") == cat][:10])

    result = engine.process_records(sampled, aliases)
    return dataset, sampled, result


def test_no_empty_chunks(processed_engine_results):
    _, _, result = processed_engine_results
    for ch in result["child_chunks"]:
        assert ch["text"].strip(), f"Empty chunk text in {ch['chunk_id']}"
        assert ch["token_count"] > 0


def test_parent_child_linking(processed_engine_results):
    _, _, result = processed_engine_results
    parent_ids = {p["chunk_id"] for p in result["parent_chunks"]}

    for child in result["child_chunks"]:
        assert child["parent_chunk_id"] in parent_ids, (
            f"Child {child['chunk_id']} has invalid parent {child['parent_chunk_id']}"
        )


def test_integrity_validator_runs(processed_engine_results):
    _, sampled, result = processed_engine_results
    validator = IntegrityValidator(sampled)
    val_res = validator.validate_all(
        result["child_chunks"],
        result["parent_chunks"],
        result["source_to_chunk_mapping"],
    )
    assert val_res["is_valid"] is True
    assert val_res["error_count"] == 0

