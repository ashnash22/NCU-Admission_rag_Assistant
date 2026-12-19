"""
Automated Test Suite for Task 1.2 — NCU RAG Data Correction and Audit Remediation.
Verifies all 10 requirements specified in Task 1.2 prompt.
"""

import json
import pytest
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
V2 = ROOT / "data" / "processed_v2"
NORMALIZED_RECORDS_PATH = V2 / "normalized_dataset" / "normalized_records.json"
ALIASES_PATH = V2 / "normalized_dataset" / "programme_aliases.json"
REPORTS_DIR = V2 / "reports"

@pytest.fixture(scope="module")
def records():
    assert NORMALIZED_RECORDS_PATH.exists(), "normalized_records.json not found in processed_v2"
    data = json.loads(NORMALIZED_RECORDS_PATH.read_text(encoding="utf-8"))
    return data

@pytest.fixture(scope="module")
def aliases():
    assert ALIASES_PATH.exists(), "programme_aliases.json not found in processed_v2"
    return json.loads(ALIASES_PATH.read_text(encoding="utf-8"))

# 1. All 285 original records preserved
def test_all_285_records_preserved(records):
    assert len(records) == 285, f"Expected 285 records, got {len(records)}"
    cat_counts = Counter(r["category"] for r in records)
    assert cat_counts["ADMISSION_POLICIES"] == 122
    assert cat_counts["ELIGIBILITY"] == 39
    assert cat_counts["FEE_STRUCTURE"] == 87
    assert cat_counts["SCHOLARSHIPS"] == 37

# 2. All document IDs are unique
def test_all_document_ids_unique(records):
    ids = [r["document_id"] for r in records]
    assert len(ids) == len(set(ids)), f"Duplicate IDs detected: {[k for k, v in Counter(ids).items() if v > 1]}"

# 3. BBA-LL.B fee mapping is correct
def test_bba_llb_fee_mapping(records):
    sol_001 = [r for r in records if r["document_id"] == "fee_pdf_source_fee_pdf_sol_001"]
    assert len(sol_001) == 1
    r = sol_001[0]
    assert r["programme"] == "BBA-LL.B (Hons)"
    assert r["original_programme_name"] == "Integrated BBA"
    assert r["attributes"]["year_1_total_annual_fee_inr"] == 213000
    assert r["attributes"]["year_1_tuition_inr"] == 170400
    assert r["attributes"]["year_1_dev_inr"] == 42600
    assert r["attributes"]["arithmetic_verified"] is True
    assert r["attributes"]["caution_money_deposit_inr"] == 10000
    assert r["attributes"]["caution_money_refundable"] is True
    assert r["attributes"]["caution_money_separated"] is True

# 4. All programme mappings are valid
def test_all_programme_mappings_valid(records, aliases):
    canonical_keys = set(aliases.keys())
    allowed_special = {"Multiple / General", "University Wide", None, ""}
    invalid = []
    for r in records:
        prog = r.get("programme")
        if prog not in canonical_keys and prog not in allowed_special:
            invalid.append((r["document_id"], prog))
    assert len(invalid) == 0, f"Found unmapped/invalid programmes in records: {invalid}"

# 5. Fee conflicts verified and reconciled with provenance preserved
def test_no_fee_conflicts_silently_resolved(records):
    # Check BTech CSE: SOET Policy (295,000) and Fee Selector/PDF (327,500) must both exist
    soet_policy_fees = [
        r for r in records
        if r["source_file"] == "source_policy_soet.txt"
        and r.get("attributes", {}).get("extracted_fees", {}).get("BTech CSE") == 295000
    ]
    assert len(soet_policy_fees) >= 1, "SOET policy BTech CSE fee (295,000) missing"

    fee_selector_cse = [
        r for r in records
        if r["source_file"] == "source_fee_structure_main.txt"
        and r.get("programme") == "BTech CSE"
        and r.get("attributes", {}).get("total_annual_fee_inr") == 327500
    ]
    assert len(fee_selector_cse) >= 1, "Fee selector BTech CSE fee (327,500) missing"

    # Both records exist and carry human verification reconciliation metadata
    assert soet_policy_fees[0]["validation_status"] == "validated"
    assert soet_policy_fees[0].get("human_verification") is not None
    assert fee_selector_cse[0]["validation_status"] == "validated"
    assert fee_selector_cse[0].get("human_verification") is not None
    assert fee_selector_cse[0]["attributes"]["total_annual_fee_inr"] == 327500

# 6. No unrelated records inherit a programme-level conflict flag
def test_no_unrelated_records_inherit_conflict_flag(records):
    # Check an unrelated record (e.g. general rule or conduct policy) for BBA-LL.B or MBA
    unrelated_policy = [
        r for r in records
        if r.get("programme") == "BBA-LL.B (Hons)"
        and r["content_type"] == "policy_general_rules"
    ]
    assert len(unrelated_policy) >= 1
    # Should NOT be flagged with conflict
    assert unrelated_policy[0]["validation_status"] == "validated"

    # Check an unrelated eligibility rule for MBA or BBA General
    unrelated_elig = [
        r for r in records
        if r.get("programme") == "MBA"
        and r["content_type"] == "policy_refund_rules"
    ]
    assert len(unrelated_elig) >= 1
    assert unrelated_elig[0]["validation_status"] == "validated"

# 7. Entrance examination entities retain source attribution
def test_entrance_examination_source_attribution(records):
    exam_records = [
        r for r in records
        if r.get("entities", {}).get("entrance_examinations")
    ]
    assert len(exam_records) > 0
    for r in exam_records:
        src = r["entities"].get("entrance_exam_source")
        assert src is not None, f"Record {r['document_id']} missing entrance_exam_source"
        assert src.get("source_file") == r["source_file"]

# 8. Fee arithmetic remains correct
def test_fee_arithmetic_integrity(records):
    for r in records:
        attrs = r.get("attributes", {})
        tuition = attrs.get("tuition_fee_inr")
        dev = attrs.get("development_fee_inr")
        total = attrs.get("total_annual_fee_inr")
        if tuition is not None and dev is not None and total is not None:
            assert tuition + dev == total, f"Arithmetic mismatch in {r['document_id']}: {tuition} + {dev} != {total}"

        y1_tuit = attrs.get("year_1_tuition_inr")
        y1_dev = attrs.get("year_1_dev_inr")
        y1_tot = attrs.get("year_1_total_annual_fee_inr")
        if y1_tuit is not None and y1_dev is not None and y1_tot is not None:
            assert y1_tuit + y1_dev == y1_tot, f"Year 1 arithmetic mismatch in {r['document_id']}: {y1_tuit} + {y1_dev} != {y1_tot}"

# 9. Refundable deposits remain separate
def test_refundable_deposits_separate(records):
    for r in records:
        attrs = r.get("attributes", {})
        caution = attrs.get("caution_money_deposit_inr")
        if caution is not None and caution > 0:
            assert attrs.get("caution_money_refundable") is True
            assert attrs.get("caution_money_separated") is True

# 10. All metadata and provenance fields preserved
def test_metadata_provenance_preserved(records):
    required_fields = ["document_id", "category", "university", "academic_year", "source_file", "source_section", "content_type", "normalized_content", "validation_status"]
    for r in records:
        for f in required_fields:
            assert f in r, f"Field {f} missing from record {r.get('document_id')}"
            assert r[f] is not None and str(r[f]).strip() != "", f"Field {f} empty in record {r.get('document_id')}"

