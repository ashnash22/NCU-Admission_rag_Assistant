"""
test_context_management.py — Automated Unit Tests for Category D: Context Management.

Tests:
- Parent context inclusion
- Context deduplication
- Token budget enforcement & truncation
- Retention of conflicting assertions
- Removal of empty/irrelevant fragments
"""

import pytest
from scripts.task5.context_assembler import GenerationContextAssembler
from scripts.task5.evidence_validator import EvidenceValidator
from scripts.task5.response_schema import ConflictWarning


class TestContextManagement:

    def test_deduplication(self):
        validator = EvidenceValidator()
        raw_chunks = [
            {"chunk_id": "c1", "text": "Identical chunk text repeated here for testing purposes."},
            {"chunk_id": "c2", "text": "Identical chunk text repeated here for testing purposes."},
            {"chunk_id": "c3", "text": "A different chunk text providing new details."},
        ]
        filtered = validator.validate_and_filter_chunks(raw_chunks, "query", "GENERAL_ADMISSION")
        assert len(filtered) == 2
        assert filtered[0]["chunk_id"] == "c1"
        assert filtered[1]["chunk_id"] == "c3"

    def test_parent_context_inclusion(self):
        assembler = GenerationContextAssembler()
        chunks = [
            {
                "chunk_id": "child_01",
                "source_file": "doc1.txt",
                "text": "Child chunk text.",
                "parent_text": "This is extended parent background context that enriches the child.",
            }
        ]
        assembled = assembler.assemble_context(chunks)
        assert "Extended Context" in assembled["formatted_evidence_text"]
        assert "extended parent background context" in assembled["formatted_evidence_text"]

    def test_token_budget_enforcement(self):
        # Set artificially low token budget (e.g. 50 tokens)
        assembler = GenerationContextAssembler(max_context_tokens=50, max_chunks=10)
        chunks = [
            {"chunk_id": f"c_{i}", "source_file": "doc.txt", "text": f"This is chunk number {i} with lots of additional text content filling up the window." * 5}
            for i in range(10)
        ]
        assembled = assembler.assemble_context(chunks)
        # Should truncate before taking all 10 chunks
        assert assembled["included_chunk_count"] < 10

    def test_conflict_preservation_in_context(self):
        assembler = GenerationContextAssembler()
        chunks = [{"chunk_id": "c1", "source_file": "soet.txt", "text": "Fee is 295000"}]
        conflicts = [
            ConflictWarning(
                field_name="annual_fee",
                programme="BTech CSE",
                conflicting_entries=[
                    {"source": "soet.txt", "annual_fee_inr": 295000},
                    {"source": "fees.txt", "annual_fee_inr": 327500},
                ],
                explanation="Official sources disagree",
            )
        ]
        assembled = assembler.assemble_context(chunks, conflicts=conflicts)
        assert "NOTICE OF RESOLVED" in assembled["formatted_evidence_text"]
        assert "295,000" in assembled["formatted_evidence_text"]
        assert "327,500" in assembled["formatted_evidence_text"]

