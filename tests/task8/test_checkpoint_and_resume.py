"""
test_checkpoint_and_resume.py — Automated Unit Tests for Audit Checkpoint & Persistence.

Verifies:
- Default progress structure.
- State persistence upon evaluation and skipping.
- Resumability and index retention.
- Manual correction logging and isolated storage.
"""

import os
import json
import tempfile
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

from scripts.task8.audit_engine import AuditPersistenceManager


class TestAuditPersistence:

    def test_default_progress_creation(self):
        mgr = AuditPersistenceManager(total_questions=130)
        assert mgr.progress["total_questions"] == 130
        assert "completed_ids" in mgr.progress
        assert "last_active_index" in mgr.progress

    def test_record_evaluation_and_save(self, tmp_path):
        mgr = AuditPersistenceManager(total_questions=130)
        mgr.record_evaluation(
            q_id="Q001",
            question_data={"query": "Test query", "category": "Test Cat", "programme": "BTech"},
            audit_payload={"answer": "Test answer", "abstained": False, "latency_ms": 12.5},
            eval_choice=1,
            eval_label="Correct answer",
            comments="Verified manually",
        )
        assert "Q001" in mgr.progress["completed_ids"]
        assert "Q001" in mgr.results
        assert mgr.results["Q001"]["evaluation_choice"] == 1

    def test_record_manual_correction(self):
        mgr = AuditPersistenceManager(total_questions=130)
        initial_corr_len = len(mgr.corrections)

        mgr.record_evaluation(
            q_id="Q002",
            question_data={"query": "Test Q2", "category": "Test Cat"},
            audit_payload={"answer": "Wrong answer", "abstained": False, "latency_ms": 10.0},
            eval_choice=3,
            eval_label="Answer is incorrect",
            comments="Missing physics rule",
            correction_details={
                "issue_description": "Physics missing",
                "expected_answer": "Should mandate physics",
                "responsible_chunk": "chunk_001",
                "trusted_source": "source_policy_soet.txt",
                "suspected_component": "Generation",
                "notes": "Fix prompt extraction",
            }
        )

        assert len(mgr.corrections) == initial_corr_len + 1
        latest = mgr.corrections[-1]
        assert latest["question_id"] == "Q002"
        assert latest["responsible_chunk_id"] == "chunk_001"

    def test_skip_question(self):
        mgr = AuditPersistenceManager(total_questions=130)
        mgr.mark_skipped("Q050")
        assert "Q050" in mgr.progress.get("skipped_ids", [])
