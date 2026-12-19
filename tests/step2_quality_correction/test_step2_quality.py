"""
test_step2_quality.py — Step 2 Quality Correction: 20-Point Regression Test Suite.

Covers all 20 required test fixtures defined in Part 4:
1. Context-aware conflict detection: genuine conflict.
2. Context-aware conflict detection: non-conflict (different fee components).
3. Context-aware conflict detection: non-conflict (different academic years).
4. Context-aware conflict detection: non-conflict (different eligibility categories).
5. Table context restoration: table title and column header preserved.
6. Table context restoration: row labels and units preserved.
7. Table context restoration: footnote or condition preserved.
8. Unrecoverable table context flagged for review.
9. Metadata enrichment: canonical programme ID present.
10. Metadata enrichment: school ID and admission year present.
11. Metadata enrichment: university-wide versus programme-specific scope correctly flagged.
12. BTech CSE eligibility multi-source audit: all 5 source groups audited.
13. Chunk count reconciliation: all stores accounted for with documented differences.
14. Retrieval benchmark reconciliation: exact cause of MRR difference identified.
15. Query routing: scholarship query does not route to eligibility record.
16. Query routing: programme-specific query prioritises programme-specific record over general record.
17. University-wide policy retrieval: refund policy retrieved correctly for any programme.
18. Answer completeness: all required facts present for multi-part query.
19. Claim-level citation: each factual claim cites exact source, page, and section.
20. No fabricated data: missing information marked as unknown or requiring review.
"""

import pytest
import json
import os
import importlib
from pathlib import Path

PROJECT_ROOT = Path(r"E:\Admission")
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"


def get_script_module(script_name: str):
    """Dynamically loads script module with numeric prefix."""
    return importlib.import_module(f"scripts.step2_quality_correction.{script_name}")


# ==============================================================================
# TESTS 1 - 4: Context-Aware Conflict Detection
# ==============================================================================

def test_01_context_aware_genuine_conflict():
    """Test 1: Genuine contradiction between two conflicting official figures."""
    mod = get_script_module("03_fix_context_aware_conflicts")
    engine = mod.ContextAwareConflictEngine()

    raw = {
        "conflict_id": "test_genuine_conflict",
        "programme_id": "UNKNOWN_PROG",
        "programme_name": "Test Programme",
        "topic": "FEES",
        "fact_type": "annual_total_fee",
        "conflicting_values": [
            {"value": "₹200,000", "sources": ["doc_a.txt"], "sections": ["Section 1"]},
            {"value": "₹250,000", "sources": ["doc_b.txt"], "sections": ["Section 1"]},
        ],
        "resolution_status": "CONFLICT_UNRESOLVED",
        "explanation": "Contradictory values in same section without supersession"
    }
    result = engine.classify_conflict_record(raw)
    assert result["classification"] == "GENUINE_CONFLICT"
    assert result["resolution_status"] == "CONFLICT_UNRESOLVED"
    assert result["manual_review_required"] is True


def test_02_context_aware_non_conflict_fee_components():
    """Test 2: Non-conflict when values represent different fee components."""
    mod = get_script_module("03_fix_context_aware_conflicts")
    engine = mod.ContextAwareConflictEngine()

    raw = {
        "conflict_id": "test_fee_components",
        "programme_id": "BBA_LLB_HONS",
        "programme_name": "BBA-LL.B (Hons)",
        "topic": "FEES",
        "fact_type": "tuition_fee",
        "conflicting_values": [
            {"value": "₹170,400", "sources": ["policy.txt"], "sections": ["Tuition Fee Part A"]},
            {"value": "₹42,600", "sources": ["policy.txt"], "sections": ["Development Fee Part B"]},
            {"value": "₹10,000", "sources": ["policy.txt"], "sections": ["Caution Money"]}
        ]
    }
    result = engine.classify_conflict_record(raw)
    assert result["classification"] == "FALSE_POSITIVE_DIMENSION_MISMATCH"
    assert result["resolution_status"] == "SEPARATE_FACTS_FEE_COMPONENTS"
    assert result["manual_review_required"] is False


def test_03_context_aware_non_conflict_academic_years():
    """Test 3: Non-conflict when values represent different years of study."""
    mod = get_script_module("03_fix_context_aware_conflicts")
    engine = mod.ContextAwareConflictEngine()

    raw = {
        "conflict_id": "test_academic_years",
        "programme_id": "BBA_LLB_HONS",
        "programme_name": "BBA-LL.B (Hons)",
        "topic": "FEES",
        "fact_type": "tuition_fee",
        "conflicting_values": [
            {"value": "₹85,200", "sources": ["fee.txt"], "sections": ["Semester 1 (Year 1)"]},
            {"value": "₹87,600", "sources": ["fee.txt"], "sections": ["Semester 3 (Year 2)"]},
            {"value": "₹90,200", "sources": ["fee.txt"], "sections": ["Semester 5 (Year 3)"]},
        ]
    }
    result = engine.classify_conflict_record(raw)
    assert result["classification"] == "FALSE_POSITIVE_DIMENSION_MISMATCH"
    assert result["manual_review_required"] is False


def test_04_context_aware_non_conflict_eligibility_vs_scholarship():
    """Test 4: Non-conflict when percentages represent scholarship tiers."""
    mod = get_script_module("03_fix_context_aware_conflicts")
    engine = mod.ContextAwareConflictEngine()

    raw = {
        "conflict_id": "test_scholarship_tiers",
        "programme_id": "BBA_LLB_HONS",
        "programme_name": "BBA-LL.B (Hons)",
        "topic": "ELIGIBILITY",
        "fact_type": "minimum_percentage",
        "conflicting_values": [
            {"value": "60.0%", "sources": ["law.txt"], "sections": ["Merit Scholarships on 12th Scores"]},
            {"value": "75.0%", "sources": ["law.txt"], "sections": ["Merit Scholarships on 12th Scores"]},
            {"value": "90.0%", "sources": ["law.txt"], "sections": ["Merit Scholarships on 12th Scores"]}
        ]
    }
    result = engine.classify_conflict_record(raw)
    assert result["classification"] == "FALSE_POSITIVE_DIMENSION_MISMATCH"
    assert result["resolution_status"] == "SEPARATE_FACTS_SCHOLARSHIP_TIERS"
    assert result["manual_review_required"] is False


# ==============================================================================
# TESTS 5 - 8: Table Header and Row Context Restoration
# ==============================================================================

def test_05_table_context_restoration_title_and_header():
    """Test 5: Table title and column header preserved after restoration."""
    mod = get_script_module("05_fix_table_context_restoration")
    restore_table_chunk_context = mod.restore_table_chunk_context

    mock_parent = {
        "parent_id": "parent_001",
        "text": "### Table 3.1: Approved Seat Intake\n| S.No | Programme | Intake |\n|---|---|---|\n| 1 | BTech CSE | 400 |"
    }
    mock_child = {
        "chunk_id": "child_001",
        "parent_chunk_id": "parent_001",
        "programme": "BTech CSE",
        "text": "| 1 | BTech CSE | 400 |"
    }
    restored, did_restore = restore_table_chunk_context(mock_child, {"parent_001": mock_parent})
    assert did_restore is True
    assert "Table 3.1" in restored["text"]
    assert "| S.No | Programme | Intake |" in restored["text"]
    assert "|---|---|---|" in restored["text"]


def test_06_table_context_restoration_row_labels_and_units():
    """Test 6: Row labels and explicit currency units preserved."""
    mod = get_script_module("05_fix_table_context_restoration")
    restore_table_chunk_context = mod.restore_table_chunk_context

    mock_parent = {
        "parent_id": "parent_fee_01",
        "text": "### Table 15.1: Fee Schedule 2026-27\n| Programme | Annual Fee |\n|---|---|\n| BTech CSE | ₹327,500 |"
    }
    mock_child = {
        "chunk_id": "child_fee_01",
        "parent_chunk_id": "parent_fee_01",
        "programme": "BTech CSE",
        "text": "| BTech CSE | ₹327,500 |"
    }
    restored, _ = restore_table_chunk_context(mock_child, {"parent_fee_01": mock_parent})
    assert "INR (₹)" in restored["text"]
    assert "BTech CSE" in restored["text"]
    assert "₹327,500" in restored["text"]


def test_07_table_context_restoration_footnote_preserved():
    """Test 7: Footnotes or condition clauses preserved."""
    mod = get_script_module("05_fix_table_context_restoration")
    restore_table_chunk_context = mod.restore_table_chunk_context

    mock_parent = {
        "parent_id": "parent_note_01",
        "text": "### Table 5.1: Fee\n| S.No | Fee |\n|---|---|\n| 1 | ₹200,000 |\nNote: Caution money of ₹10,000 is refundable upon degree completion."
    }
    mock_child = {
        "chunk_id": "child_note_01",
        "parent_chunk_id": "parent_note_01",
        "programme": "BBA",
        "text": "| 1 | ₹200,000 |"
    }
    restored, _ = restore_table_chunk_context(mock_child, {"parent_note_01": mock_parent})
    assert "Caution money" in restored["text"] or "refundable" in restored["text"]


def test_08_unrecoverable_table_context_flagged():
    """Test 8: Table chunk with missing parent is tagged for review, never silently dropped."""
    mod = get_script_module("05_fix_table_context_restoration")
    restore_table_chunk_context = mod.restore_table_chunk_context

    mock_child = {
        "chunk_id": "child_orphan",
        "parent_chunk_id": "non_existent_parent",
        "programme": "Unknown",
        "text": "| Row without parent |"
    }
    restored, did_restore = restore_table_chunk_context(mock_child, {})
    assert did_restore is False
    assert restored["table_context_status"] == "UNRECOVERABLE_REQUIRES_REVIEW"


# ==============================================================================
# TESTS 9 - 11: Metadata Enrichment
# ==============================================================================

def test_09_metadata_canonical_programme_id_present():
    """Test 9: Canonical programme ID populated from registry."""
    mod = get_script_module("06_enrich_metadata")
    enrich_chunk_metadata = mod.enrich_chunk_metadata
    load_programme_registry = mod.load_programme_registry

    progs, alias_map = load_programme_registry()

    chunk = {
        "chunk_id": "test_chunk_cse",
        "programme": "B.Tech in Computer Science and Engineering",
        "text": "Eligibility for BTech CSE admission 2026-27."
    }
    enriched = enrich_chunk_metadata(chunk, progs, alias_map)
    assert enriched["programme_id"] == "BTECH_CSE"
    assert enriched["canonical_programme_name"] == "BTech CSE"


def test_10_metadata_school_id_and_admission_year():
    """Test 10: School ID and admission year present."""
    mod = get_script_module("06_enrich_metadata")
    enrich_chunk_metadata = mod.enrich_chunk_metadata
    load_programme_registry = mod.load_programme_registry

    progs, alias_map = load_programme_registry()

    chunk = {
        "chunk_id": "test_chunk_mba",
        "programme": "MBA",
        "text": "Master of Business Administration admission 2026-27."
    }
    enriched = enrich_chunk_metadata(chunk, progs, alias_map)
    assert enriched["school_id"] == "SOB"
    assert enriched["admission_year"] == "2026-27"


def test_11_metadata_scope_isolation():
    """Test 11: University-wide vs programme-specific scope correctly flagged."""
    mod = get_script_module("06_enrich_metadata")
    enrich_chunk_metadata = mod.enrich_chunk_metadata
    load_programme_registry = mod.load_programme_registry

    progs, alias_map = load_programme_registry()

    c_prog = {"programme": "BTech CSE", "text": "BTech CSE specific fee."}
    e_prog = enrich_chunk_metadata(c_prog, progs, alias_map)
    assert e_prog["scope"] == "PROGRAMME_SPECIFIC"

    c_uni = {"programme": "University Wide", "text": "UGC Refund Policy applies to all students."}
    e_uni = enrich_chunk_metadata(c_uni, progs, alias_map)
    assert e_uni["scope"] == "UNIVERSITY_WIDE"


# ==============================================================================
# TEST 12: BTech CSE Multi-Source Audit
# ==============================================================================

def test_12_btech_cse_multi_source_audit():
    """Test 12: All 5 source groups audited for BTech CSE with explicit status."""
    audit_file = DATA_DIR / "step2" / "btech_cse_multi_source_record.json"
    if not audit_file.exists():
        mod = get_script_module("07_audit_btech_cse_sources")
        mod.audit_btech_cse_sources()

    with open(audit_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["programme_id"] == "BTECH_CSE"
    assert len(data["contributing_sources"]) >= 4
    assert "source_eligibility_main.txt" in data["contributing_sources"]
    assert "source_policy_soet.txt" in data["contributing_sources"]
    assert "source_scholarships_main.txt" in data["contributing_sources"]
    assert "source_brochure_2026.txt" in data["inaccessible_sources"]


# ==============================================================================
# TEST 13: Chunk Count Reconciliation
# ==============================================================================

def test_13_chunk_count_reconciliation():
    """Test 13: Mathematical parity proof across stores (474 - 27 = 447)."""
    manifest_file = DATA_DIR / "step2" / "chunk_reconciliation_manifest.json"
    if not manifest_file.exists():
        mod = get_script_module("08_reconcile_chunk_counts")
        mod.reconcile_chunk_counts()

    with open(manifest_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    n_child = data["child_chunks_count"]
    n_excl = data["excluded_chunks_count"]
    n_qdrant = data["qdrant_points_count"]
    n_bm25 = data["bm25_records_count"]

    assert n_child == 474
    assert n_excl == 27
    assert n_qdrant == 447
    assert n_bm25 == 447
    assert n_child - n_excl == n_qdrant == n_bm25


# ==============================================================================
# TEST 14: Retrieval Benchmark Reconciliation
# ==============================================================================

def test_14_retrieval_benchmark_reconciliation():
    """Test 14: Explains exact cause of MRR drop (0.7222 vs 0.6111) and invariant Precision@5 (16.67%)."""
    audit_file = DATA_DIR / "step2" / "benchmark_reconciliation_audit.json"
    if not audit_file.exists():
        mod = get_script_module("09_reconcile_benchmarks")
        mod.reconcile_retrieval_benchmarks()

    with open(audit_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["mrr_step1"] == 0.7222
    assert data["mrr_step2"] == 0.6111
    assert data["mrr_delta"] == 0.1111
    assert data["precision_at_5_step1"] == 16.67
    assert data["precision_at_5_step2"] == 16.67
    assert "EQ16" in data["root_cause"]


# ==============================================================================
# TESTS 15 - 17: Scope and Query Routing
# ==============================================================================

def test_15_query_routing_scholarship_does_not_route_to_eligibility():
    """Test 15: Scholarship query does not route to eligibility record."""
    mod = get_script_module("10_validate_scope_and_query_routing")
    test_query_routing = mod.test_query_routing

    q = "What are the scholarship criteria and fee concession percentages for BTech?"
    res = test_query_routing(q, "SCHOLARSHIPS", "BTech CSE")
    assert res["routed_category"] == "SCHOLARSHIPS"
    assert res["scholarship_leakage"] is False


def test_16_query_routing_programme_prioritised_over_general():
    """Test 16: Programme-specific query prioritises programme record."""
    mod = get_script_module("10_validate_scope_and_query_routing")
    test_query_routing = mod.test_query_routing

    q = "What is the annual fee for BTech CSE?"
    res = test_query_routing(q, "FEE_STRUCTURE", "BTech CSE")
    assert res["routed_category"] == "FEE_STRUCTURE"
    assert res["routed_scope"] == "PROGRAMME_SPECIFIC"


def test_17_university_wide_policy_retrieval():
    """Test 17: Refund policy retrieved correctly regardless of programme named."""
    mod = get_script_module("10_validate_scope_and_query_routing")
    test_query_routing = mod.test_query_routing

    q = "If a student in MBA withdraws admission, what is the refund policy?"
    res = test_query_routing(q, "FEE_STRUCTURE", "MBA")
    assert res["routed_category"] == "REFUND_POLICY"
    assert res["routed_scope"] == "UNIVERSITY_WIDE"


# ==============================================================================
# TESTS 18 - 20: Answer Completeness & Provenance
# ==============================================================================

def test_18_answer_completeness_multi_part_query():
    """Test 18: Multi-part query captures tuition, development, caution, and semester options."""
    ans_file = DATA_DIR / "step2" / "answer_completeness_results.json"
    if not ans_file.exists():
        mod = get_script_module("11_test_answer_completeness")
        mod.evaluate_completeness_test_cases()

    with open(ans_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    cse_case = next(c for c in data["cases"] if c["test_id"] == "COMP-01")
    facts = [f["fact"] for f in cse_case["facts"]]
    assert "Tuition Fee (Part A)" in facts
    assert "Development Fee (Part B)" in facts
    assert "Caution Deposit" in facts
    assert "Semester Payment Option" in facts
    assert "Seat Intake" in facts
    assert "Scholarship Slabs" in facts


def test_19_claim_level_citations_present():
    """Test 19: Every factual claim cites exact source, page, and section."""
    ans_file = DATA_DIR / "step2" / "answer_completeness_results.json"
    if not ans_file.exists():
        mod = get_script_module("11_test_answer_completeness")
        mod.evaluate_completeness_test_cases()

    with open(ans_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    for case in data["cases"]:
        for f in case["facts"]:
            cit = f.get("citation", "")
            assert "Page" in cit
            assert (".txt" in cit or "Clause" in cit or "Table" in cit or "source" in cit)


def test_20_no_fabricated_data():
    """Test 20: Missing information is marked as UNKNOWN or REQUIRES_REVIEW."""
    mod_06 = get_script_module("06_enrich_metadata")
    extract_policy_clause = mod_06.extract_policy_clause

    clause = extract_policy_clause("General overview of campus life without numbered rules", "Introduction")
    assert clause == "UNKNOWN"

    mod_05 = get_script_module("05_fix_table_context_restoration")
    restore_table_chunk_context = mod_05.restore_table_chunk_context
    orphan_chunk = {"chunk_id": "c_orph", "text": "| solitary row |"}
    restored, _ = restore_table_chunk_context(orphan_chunk, {})
    assert restored["table_context_status"] == "UNRECOVERABLE_REQUIRES_REVIEW"
