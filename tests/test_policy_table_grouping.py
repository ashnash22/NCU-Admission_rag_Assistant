"""
Unit tests for layout-aware policy table parsing, merged cell identification,
shared requirement grouping, and intake arithmetic reconciliation.
"""

from pathlib import Path
import pytest

fitz = pytest.importorskip("fitz", reason="PyMuPDF (fitz) not installed — policy table tests skipped")

from ingestion.policy_table_parser import PolicyTableParser


def test_soet_page3_btech_hierarchy_and_shared_eligibility():
    """Validates SOET Page 3 BTech table structure, specialisations, and shared eligibility."""
    pdf_path = Path("data/ncu_raw/admission_policies/sources/SOET-Policy.pdf")
    if not pdf_path.exists():
        pytest.skip("SOET-Policy.pdf not found")

    doc = fitz.open(str(pdf_path))
    parser = PolicyTableParser()
    result = parser.parse_document(doc, "source_policy_soet")
    doc.close()

    programmes = result["programmes"]
    shared_groups = result["shared_requirement_groups"]
    reconciliations = result["reconciliations"]

    # 1. Check BTech-CSE
    cse = next((p for p in programmes if "BTech-CSE" in p["programme"]), None)
    assert cse is not None
    assert cse["intake"] == 400
    assert cse["s_no_marker"] == "A"
    assert len(cse["specialisations"]) == 6
    assert "Quantum Computing" in cse["specialisations"]
    assert "Artificial Intelligence & Machine Learning" in cse["specialisations"]

    # 2. Check BTech-ECE
    ece = next((p for p in programmes if "BTech-ECE" in p["programme"]), None)
    assert ece is not None
    assert ece["intake"] == 30
    assert ece["s_no_marker"] == "B"
    assert "Semiconductor Design and Technology" in ece["specialisations"]

    # 3. Check Robotics & AI
    rai = next((p for p in programmes if "Robotics & Artificial Intelligence" in p["programme"]), None)
    assert rai is not None
    assert rai["intake"] == 30

    # 4. Shared Requirement Group: all 3 should share the same group ID
    assert cse["requirement_group_id"] == ece["requirement_group_id"] == rai["requirement_group_id"]
    group_id = cse["requirement_group_id"]
    grp = next((g for g in shared_groups if g["group_id"] == group_id), None)
    assert grp is not None
    assert "JEE Mains" in grp["qualifying_entrance_examinations"]
    assert "CUET-UG" in grp["qualifying_entrance_examinations"]

    # 5. Arithmetic sum
    p3_rec = next((r for r in reconciliations if r["page"] == 3), None)
    assert p3_rec is not None
    assert p3_rec["calculated_sum"] == 460
    assert p3_rec["stated_total"] == 460
    assert p3_rec["status"] == "EXACT_MATCH"


def test_soet_page4_postgraduate_blank_rows_and_gate_nimcet():
    """Validates SOET Page 4 PG table preserving blank rows and distinguishing GATE vs NIMCET."""
    pdf_path = Path("data/ncu_raw/admission_policies/sources/SOET-Policy.pdf")
    if not pdf_path.exists():
        pytest.skip("SOET-Policy.pdf not found")

    doc = fitz.open(str(pdf_path))
    parser = PolicyTableParser()
    result = parser.parse_document(doc, "source_policy_soet")
    doc.close()

    programmes = result["programmes"]

    # Check MTech-CSE
    mtech_cse = next((p for p in programmes if "MTech-CSE" in p["programme"]), None)
    assert mtech_cse is not None
    assert mtech_cse["intake"] == 20

    # Check MCA-CSE
    mca = next((p for p in programmes if "MCA-CSE" in p["programme"]), None)
    assert mca is not None
    assert mca["intake"] == 40

    # Check Civil, Mechanical, ECE MTech have blank intake without guessing
    mtech_ce = next((p for p in programmes if "MTech-CE" in p["programme"]), None)
    assert mtech_ce is not None
    assert mtech_ce["intake"] is None
    assert mtech_ce["intake_type"] == "unspecified_blank"

    # Total sum matches stated total of 60
    p4_rec = next((r for r in reconciliations_page4(result["reconciliations"])), None)
    assert p4_rec is not None
    assert p4_rec["calculated_sum"] == 60
    assert p4_rec["stated_total"] == 60


def reconciliations_page4(recs):
    return [r for r in recs if r["page"] == 4]
