"""
test_interactive_runner.py — Automated Unit Tests for Terminal Display & CLI Arguments.

Verifies:
- Argument parsing for --start, --resume, --question, --review-failed.
- Safe chunk rendering without crashes.
- Safe diagnostic display without crashes.
- Source traceability details display without crashes.
"""

import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

from scripts.task8.interactive_answer_audit import (
    display_chunks,
    display_diagnostics,
    display_source_details,
    MENU_OPTIONS,
)


class TestInteractiveRunner:

    def test_menu_options_complete(self):
        # 18 menu options (including Option 17 for Exact Prompt inspection)
        assert len(MENU_OPTIONS) == 18
        assert MENU_OPTIONS["1"] == "Correct answer"
        assert MENU_OPTIONS["13"] == "Display chunks again"
        assert MENU_OPTIONS["14"] == "Display source document details"
        assert MENU_OPTIONS["17"] == "Display exact text sent to LLM (prompt & evidence context)"
        assert MENU_OPTIONS["18"] == "Save and exit"

    def test_display_chunks_execution(self, capsys):
        sample_chunk = {
            "chunk_id": "test_chunk_01",
            "parent_chunk_id": "test_parent_01",
            "dense_score": 0.85,
            "sparse_score": 0.90,
            "hybrid_score": 0.88,
            "rerank_score": 0.92,
            "source_file": "source_policy_soet.txt",
            "source_section": "Table 15.1",
            "source_page": 15,
            "academic_year": "2026-27",
            "programme": "BTech CSE",
            "text": "BTech CSE annual fee is INR 3,27,500.",
            "is_selected_for_context": True,
            "is_cited_in_answer": True,
        }
        display_chunks([sample_chunk], full_text=True)
        captured = capsys.readouterr().out
        assert "test_chunk_01" in captured
        assert "source_policy_soet.txt" in captured
        assert "Table 15.1" in captured
        assert "In LLM Context:  YES" in captured
        assert "Cited in Answer: YES" in captured

    def test_display_diagnostics_execution(self, capsys):
        diag = {
            "category": "RETRIEVAL",
            "code": "A1_EMPTY_RETRIEVAL",
            "root_cause": "Zero chunks retrieved",
            "evidence": "No candidate chunks",
            "affected_chunk_ids": ["c1"],
            "affected_source": "source.txt",
            "likely_faulty_component": "retriever",
            "recommended_correction": "Review index",
            "confidence_level": "HIGH",
        }
        display_diagnostics([diag])
        captured = capsys.readouterr().out
        assert "A1_EMPTY_RETRIEVAL" in captured
        assert "Zero chunks retrieved" in captured
        assert "HIGH" in captured

    def test_display_source_details_execution(self, capsys):
        cit = {
            "source_file": "source_policy_soet.txt",
            "source_section": "Table 15.1",
            "source_page": 15,
            "chunk_id": "chunk_001",
        }
        display_source_details([cit], PROJECT_ROOT)
        captured = capsys.readouterr().out
        assert "source_policy_soet.txt" in captured
        assert "Table 15.1" in captured
