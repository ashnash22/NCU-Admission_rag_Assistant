"""
Tests for durable SQLite checkpointing, resume logic, hash comparison,
atomic writes, retry handling, and validation reporting.
"""

from pathlib import Path
import pytest

from ingestion.checkpoint_manager import CheckpointManager
from ingestion.output_writer import OutputWriter
from ingestion.state_store import StateStore
from ingestion.validators import DataValidator


@pytest.fixture
def state_store(tmp_path: Path) -> StateStore:
    db_file = tmp_path / "test_state.sqlite"
    return StateStore(db_file)


def test_state_store_and_checkpoint_lifecycle(state_store: StateStore):
    """Test 16 & 17: Resume without duplicating completed output & changed source hashes triggering reprocessing."""
    mgr = CheckpointManager(state_store)

    # 1. Register new source
    src = mgr.register_discovered_source(
        source_id="src_1",
        category="eligibility",
        original_url="http://example.com/eligibility",
        source_type="HTML",
        source_title="Eligibility Main"
    )
    assert src["extraction_status"] == "DISCOVERED"

    # 2. Check should_process_source on new source
    should_proc, reason = mgr.should_process_source("src_1", "hash_v1", resume=True)
    assert should_proc is True
    assert reason == "status_DISCOVERED"

    # 3. Mark downloaded and extracted
    mgr.mark_downloaded("src_1", "/tmp/dl.html", "hash_v1", 200, "text/html")
    mgr.mark_extracting("src_1")
    mgr.mark_extracted("src_1", validation_status="VALIDATED")

    # 4. Resume check: should skip because already extracted and hash unchanged (Test 16)
    should_proc, reason = mgr.should_process_source("src_1", "hash_v1", resume=True)
    assert should_proc is False
    assert "already_extracted" in reason

    # 5. Content changed: hash differs -> triggers reprocessing! (Test 17)
    should_proc, reason = mgr.should_process_source("src_1", "hash_v2_updated", resume=True)
    assert should_proc is True
    assert reason == "content_hash_changed"


def test_atomic_file_writing(tmp_path: Path):
    """Test 18: Atomic file writing."""
    target_file = tmp_path / "output.txt"
    content = "Atomic file test line 1\nLine 2"

    OutputWriter.atomic_write_text(target_file, content)

    assert target_file.exists()
    assert target_file.read_text(encoding="utf-8") == content
    # Temporary file should not exist
    tmp_file = target_file.with_suffix(".txt.tmp")
    assert not tmp_file.exists()


def test_interrupted_downloads_and_retries(state_store: StateStore):
    """Test 15: Interrupted downloads and retries."""
    mgr = CheckpointManager(state_store)

    mgr.register_discovered_source("src_retry_test", "admission_policies", "http://example.com/file.pdf", "PDF")

    # Simulate 1st failure
    mgr.mark_failed("src_retry_test", "Connection reset", "admission_policies", "pdf_download")
    src = state_store.get_source("src_retry_test")
    assert src["extraction_status"] == "FAILED"
    assert src["retry_count"] == 1

    # Simulate 2nd failure
    mgr.mark_failed("src_retry_test", "Timeout", "admission_policies", "pdf_download")
    src = state_store.get_source("src_retry_test")
    assert src["retry_count"] == 2

    # Should still process because retries < 3
    should_proc, _ = mgr.should_process_source("src_retry_test", resume=True)
    assert should_proc is True

    # 3rd failure reaches limit
    mgr.mark_failed("src_retry_test", "Fatal 404", "admission_policies", "pdf_download")
    src = state_store.get_source("src_retry_test")
    assert src["retry_count"] == 3

    should_proc, reason = mgr.should_process_source("src_retry_test", resume=True)
    assert should_proc is False
    assert reason == "max_retries_exceeded"


def test_failed_extraction_and_incomplete_validation_report(state_store: StateStore):
    """Test 19 & 20: Failed extraction remains visible and validation reports reflect incomplete sources."""
    mgr = CheckpointManager(state_store)
    mgr.register_discovered_source("src_ok", "eligibility", "http://example.com/ok", "HTML")
    mgr.mark_extracted("src_ok")

    mgr.register_discovered_source("src_broken", "fee_structure", "http://example.com/broken", "HTML")
    mgr.mark_failed("src_broken", "HTTP 500 Server Error", "fee_structure", "fetch")

    mgr.register_discovered_source("src_pending", "scholarships", "http://example.com/pending", "HTML")

    validator = DataValidator(state_store)
    report = validator.generate_full_report()

    assert report["total_discovered_sources"] == 3
    assert report["sources_validated"] == 1
    assert report["sources_failed"] == 1  # Test 19: failed extraction visible in report
    assert report["is_complete"] is False  # Test 20: validation reports reflecting incomplete or failed sources

    issues = report["source_issues"]
    broken_issue = next(i for i in issues if i["source_id"] == "src_broken")
    assert broken_issue["status"] == "FAILED"
    assert "HTTP 500 Server Error" in broken_issue["issues"][0]
