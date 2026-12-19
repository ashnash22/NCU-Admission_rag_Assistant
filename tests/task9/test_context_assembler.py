"""
test_context_assembler.py — Automated Unit Tests for Phase 5 Enhanced Context Management.
"""

import pytest
from scripts.task9.context_assembler import EnhancedGenerationContextAssembler
from scripts.task5.response_schema import ConflictWarning


class TestEnhancedContextAssembler:

    @pytest.fixture
    def assembler(self):
        return EnhancedGenerationContextAssembler(
            max_context_tokens=4000,
            max_parent_chars=2500,
            max_chunks=10,
        )

    def test_expands_parent_chunk_up_to_2500_chars(self, assembler):
        # A parent chunk of 1,800 chars (which was dropped under old 1,200 limit)
        long_parent = "SECTION CONTEXT: " + ("Detailed syllabus and policy requirements. " * 45)
        assert len(long_parent) > 1500 and len(long_parent) <= 2500

        chunks = [
            {
                "chunk_id": "c1",
                "source_file": "source_soet.txt",
                "source_section": "1.1",
                "text": "BTech CSE requires 10+2 with PCM.",
                "parent_text": long_parent,
            }
        ]
        res = assembler.assemble_context(chunks)
        assert res["included_chunk_count"] == 1
        assert "[Section Extended Context]:" in res["formatted_evidence_text"]
        assert len(res["formatted_evidence_text"]) > 1500

    def test_context_token_budget_and_exclusion_tracking(self, assembler):
        # Set small budget to force exclusion
        tiny_assembler = EnhancedGenerationContextAssembler(max_context_tokens=120)
        chunks = [
            {"chunk_id": f"c_{i}", "source_file": f"src_{i}.txt", "text": "A" * 200}
            for i in range(5)
        ]
        res = tiny_assembler.assemble_context(chunks)
        assert res["is_context_truncated"] is True
        assert len(res["excluded_chunks"]) > 0
        assert "Context token budget exceeded" in res["excluded_chunks"][0]["reason"]

    def test_preserves_conflict_warnings_in_context(self, assembler):
        conflicts = [
            ConflictWarning(
                field_name="annual_fee",
                programme="BTech CSE",
                explanation="Policy table states 295000 vs fee schedule 327500",
                conflicting_entries=[
                    {"annual_fee_inr": 295000, "source": "source_policy_soet.txt", "section": "Table 15.1"},
                    {"annual_fee_inr": 327500, "source": "source_fee_structure_main.txt", "section": "Schedule"},
                ],
            )
        ]
        chunks = [{"chunk_id": "c1", "source_file": "src.txt", "text": "Annual fee details"}]
        res = assembler.assemble_context(chunks=chunks, conflicts=conflicts)
        assert "=== NOTICE OF CONFLICTING OFFICIAL DOCUMENTS ===" in res["formatted_evidence_text"]
        assert "295,000" in res["formatted_evidence_text"]
        assert "327,500" in res["formatted_evidence_text"]
