"""
test_task2_traceability.py — Traceability and metadata preservation tests.
"""

import json
import pytest
from pathlib import Path

from scripts.task2.load_dataset import load_dataset
from scripts.task2.chunking_engine import ChunkingEngine

BASE_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def traceability_sample():
    dataset = load_dataset(BASE_DIR, strict=False)
    records = dataset["records"][:15]
    aliases = dataset["programme_aliases"]

    engine = ChunkingEngine()
    result = engine.process_records(records, aliases)
    return records, result


def test_chunk_traceability_to_source(traceability_sample):
    records, result = traceability_sample
    rec_by_id = {r["document_id"]: r for r in records}

    for child in result["child_chunks"]:
        rec_id = child["record_id"]
        assert rec_id in rec_by_id, f"Unknown source record {rec_id}"
        orig_rec = rec_by_id[rec_id]

        # Verify key metadata preserved
        assert child["category"] == orig_rec["category"]
        assert child["academic_year"] == orig_rec["academic_year"]
        assert child["source_file"] == orig_rec["source_file"]


def test_mapping_completeness(traceability_sample):
    records, result = traceability_sample
    mapping = result["source_to_chunk_mapping"]

    for rec in records:
        doc_id = rec["document_id"]
        assert doc_id in mapping
        assert len(mapping[doc_id]) > 0

