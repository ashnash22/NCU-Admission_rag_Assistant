"""
test_step2_suite.py — Unit & Integration Test Suite for Step 2.

Implements all 20 required test cases specified in Step 2:
1. One programme mentioned in multiple documents
2. Same programme with conflicting eligibility conditions
3. Similar programme names separation (e.g. BTECH_CSE vs BTECH_CSE_AI_ML)
4. Different admission years handling
5. Programme-specific exceptions preservation
6. Missing minimum marks handling (no invented values)
7. Repeated facts across documents (deduplication with provenance retention)
8. Incomplete fee tables handling
9. Scholarship thresholds and percentages preservation
10. Incorrect programme metadata resolution
11. Unknown programme identification fallback (UNKNOWN_REVIEW_REQUIRED)
12. Missing source page numbers (legitimate None for web sources)
13. Duplicate combined record generation avoidance
14. Original chunk ID preservation
15. Original citation preservation
16. Parent-child context retrieval
17. Multi-source retrieval coverage
18. Unresolved conflict presentation
19. Historical policy handling
20. Unsupported fact rejection
"""

import pytest
import json
from pathlib import Path

from scripts.step2.programme_registry import ProgrammeResolver, CANONICAL_PROGRAMME_REGISTRY
from scripts.step2.semantic_chunker import SemanticChunkingEngine
from scripts.step2.fact_extractor import StructuredFactExtractor
from scripts.step2.evidence_aggregator import EvidenceAggregator
from scripts.step2.conflict_engine import ConflictDetectionEngine
from scripts.step2.parent_child_manager import ParentChildContextManager
from scripts.step2.provenance_validator import ProvenanceValidator


@pytest.fixture
def resolver():
    return ProgrammeResolver()


@pytest.fixture
def extractor():
    return StructuredFactExtractor()


@pytest.fixture
def aggregator():
    return EvidenceAggregator(canonical_registry=CANONICAL_PROGRAMME_REGISTRY)


@pytest.fixture
def conflict_engine():
    return ConflictDetectionEngine()


# 1. One programme mentioned in multiple documents
def test_01_one_programme_multiple_documents(aggregator):
    facts = [
        {
            "fact_id": "f1",
            "programme_id": "BTECH_CSE",
            "topic": "ELIGIBILITY",
            "fact_type": "academic_qualification",
            "fact_value": "10+2",
            "source_filename": "source_eligibility_main.txt",
            "original_chunk_id": "chunk_01",
            "admission_year": "2026-27"
        },
        {
            "fact_id": "f2",
            "programme_id": "BTECH_CSE",
            "topic": "ELIGIBILITY",
            "fact_type": "seat_intake",
            "fact_value": "400",
            "source_filename": "source_policy_soet.txt",
            "original_chunk_id": "chunk_02",
            "admission_year": "2026-27"
        }
    ]
    records = aggregator.aggregate_facts(facts)
    assert len(records) == 1
    rec = records[0]
    assert rec["programme_id"] == "BTECH_CSE"
    assert len(rec["contributing_sources"]) == 2
    assert "source_eligibility_main.txt" in rec["contributing_sources"]
    assert "source_policy_soet.txt" in rec["contributing_sources"]


# 2. Same programme with conflicting eligibility conditions
def test_02_conflicting_eligibility_conditions(aggregator):
    facts = [
        {
            "fact_id": "f1",
            "programme_id": "BTECH_CSE",
            "topic": "ELIGIBILITY",
            "fact_type": "minimum_percentage",
            "fact_value": "50%",
            "source_filename": "source_eligibility_main.txt",
            "original_chunk_id": "chunk_01",
            "admission_year": "2026-27"
        },
        {
            "fact_id": "f2",
            "programme_id": "BTECH_CSE",
            "topic": "ELIGIBILITY",
            "fact_type": "minimum_percentage",
            "fact_value": "60%",
            "source_filename": "source_policy_soet.txt",
            "original_chunk_id": "chunk_02",
            "admission_year": "2026-27"
        }
    ]
    records = aggregator.aggregate_facts(facts)
    assert len(records) == 1
    rec = records[0]
    assert len(rec["conflicts"]) == 1
    cf = rec["conflicts"][0]
    assert cf["fact_type"] == "minimum_percentage"
    # Both values preserved, never combined or averaged
    vals = [cv["value"] for cv in cf["conflicting_values"]]
    assert "50%" in vals and "60%" in vals


# 3. Similar programme names separation
def test_03_similar_programme_names_remain_separate(resolver):
    p1, _, _ = resolver.resolve("BTech CSE")
    p2, _, _ = resolver.resolve("BTech CSE AI & ML")
    p3, _, _ = resolver.resolve("BTech CSE Data Science")
    assert p1 == "BTECH_CSE"
    assert p2 == "BTECH_CSE_AI_ML"
    assert p3 == "BTECH_CSE_DS"
    assert p1 != p2 and p2 != p3


# 4. Different admission years handling
def test_04_different_admission_years_not_merged(aggregator):
    facts = [
        {
            "fact_id": "f1",
            "programme_id": "BTECH_CSE",
            "topic": "FEES",
            "fact_type": "annual_total_fee",
            "fact_value": "₹2,95,000",
            "admission_year": "2025-26",
            "source_filename": "source_archive.txt",
            "original_chunk_id": "chunk_old"
        },
        {
            "fact_id": "f2",
            "programme_id": "BTECH_CSE",
            "topic": "FEES",
            "fact_type": "annual_total_fee",
            "fact_value": "₹3,27,500",
            "admission_year": "2026-27",
            "source_filename": "source_current.txt",
            "original_chunk_id": "chunk_curr"
        }
    ]
    records = aggregator.aggregate_facts(facts)
    assert len(records) == 2
    years = [r["admission_year"] for r in records]
    assert "2025-26" in years and "2026-27" in years


# 5. Programme-specific exceptions preservation
def test_05_programme_specific_exceptions(extractor):
    chunk = {
        "chunk_id": "chunk_exc_01",
        "record_id": "rec_01",
        "category": "ELIGIBILITY",
        "programme": "BTech CSE",
        "school": "School of Engineering and Technology",
        "source_file": "source_policy_soet.txt",
        "text": "For BTech CSE candidates, relaxation of 5% in minimum marks is permitted for SC/ST and Haryana domicile candidates."
    }
    facts = extractor.extract_facts_from_chunk(chunk)
    pct_facts = [f for f in facts if f["fact_type"] in ["minimum_percentage", "relaxation_percentage"]]
    assert any("5" in f["fact_value"] for f in pct_facts)


# 6. Missing minimum marks handling
def test_06_missing_minimum_marks_no_fabrication(extractor):
    chunk = {
        "chunk_id": "chunk_no_marks",
        "record_id": "rec_no_marks",
        "category": "ELIGIBILITY",
        "programme": "MBA",
        "school": "School of Business",
        "source_file": "source_marketing.txt",
        "text": "Candidates must possess a Bachelor's Degree in any discipline and qualify CAT, XAT, or CUET-PG."
    }
    facts = extractor.extract_facts_from_chunk(chunk)
    pct_facts = [f for f in facts if f["fact_type"] == "minimum_percentage"]
    # Does not invent a minimum percentage when none is stated
    assert len(pct_facts) == 0


# 7. Repeated facts across documents
def test_07_repeated_facts_deduplicated_with_provenance(aggregator):
    facts = [
        {
            "fact_id": "f1",
            "programme_id": "BTECH_CSE",
            "topic": "ELIGIBILITY",
            "fact_type": "academic_qualification",
            "fact_value": "10+2",
            "source_filename": "source_1.txt",
            "source_page": 2,
            "source_section": "Sec A",
            "original_chunk_id": "c1",
            "admission_year": "2026-27"
        },
        {
            "fact_id": "f2",
            "programme_id": "BTECH_CSE",
            "topic": "ELIGIBILITY",
            "fact_type": "academic_qualification",
            "fact_value": "10+2",
            "source_filename": "source_2.txt",
            "source_page": 5,
            "source_section": "Sec B",
            "original_chunk_id": "c2",
            "admission_year": "2026-27"
        }
    ]
    records = aggregator.aggregate_facts(facts)
    assert len(records) == 1
    rec = records[0]
    assert rec["unique_facts_count"] == 1
    # Both source files preserved in provenance list
    prov = rec["deduplicated_facts"][0]["source_provenance"]
    assert len(prov) == 2
    sources = [p["source_filename"] for p in prov]
    assert "source_1.txt" in sources and "source_2.txt" in sources


# 8. Incomplete fee tables handling
def test_08_incomplete_fee_tables(extractor):
    chunk = {
        "chunk_id": "chunk_partial_fee",
        "record_id": "rec_fee",
        "category": "FEE_STRUCTURE",
        "programme": "MCA",
        "school": "School of Engineering and Technology",
        "source_file": "source_fee_test.txt",
        "text": "MCA Annual Tuition Fee is ₹1,40,000. Development fee not specified."
    }
    facts = extractor.extract_facts_from_chunk(chunk)
    tuition = [f for f in facts if f["fact_type"] == "tuition_fee"]
    assert len(tuition) > 0
    assert "140,000" in tuition[0]["fact_value"]


# 9. Scholarship thresholds and percentages
def test_09_scholarship_thresholds_percentages(extractor):
    chunk = {
        "chunk_id": "chunk_sch_01",
        "record_id": "rec_sch",
        "category": "SCHOLARSHIPS",
        "programme": "BTech CSE",
        "source_file": "source_scholarships_main.txt",
        "text": "Candidates with >= 95% aggregate in 10+2 receive 100% tuition waiver. Continuation requires 8.5 CGPA."
    }
    facts = extractor.extract_facts_from_chunk(chunk)
    sch_facts = [f for f in facts if f["fact_type"] == "scholarship_percentage"]
    renewal = [f for f in facts if f["fact_type"] == "renewal_criteria"]
    assert any("100%" in f["fact_value"] for f in sch_facts)
    assert len(renewal) > 0


# 10. Incorrect programme metadata resolution
def test_10_incorrect_programme_metadata_resolution(resolver):
    # Resolves through context and aliases
    prog_id, _, _ = resolver.resolve("Bachelor of Technology in Computer Science & Engineering")
    assert prog_id == "BTECH_CSE"


# 11. Unknown programme identification fallback
def test_11_unknown_programme_fallback(resolver):
    prog_id, _, method = resolver.resolve("Unknown Astrobiology Engineering", text_context="Random context")
    assert prog_id == "UNKNOWN_REVIEW_REQUIRED"


# 12. Missing source page numbers (legitimate None)
def test_12_missing_source_page_numbers(extractor):
    chunk = {
        "chunk_id": "chunk_web_page",
        "record_id": "rec_web",
        "category": "ELIGIBILITY",
        "programme": "BTech CSE",
        "source_file": "source_eligibility_main.txt",
        "source_page": None,
        "text": "BTech CSE duration is 4 years."
    }
    facts = extractor.extract_facts_from_chunk(chunk)
    assert len(facts) > 0
    assert facts[0]["source_page"] is None


# 13. Duplicate combined record generation avoidance
def test_13_no_duplicate_combined_records(aggregator):
    facts = [
        {"fact_id": "f1", "programme_id": "BTECH_CSE", "topic": "ELIGIBILITY", "fact_type": "academic_qualification", "fact_value": "10+2", "admission_year": "2026-27"},
        {"fact_id": "f2", "programme_id": "BTECH_CSE", "topic": "ELIGIBILITY", "fact_type": "academic_qualification", "fact_value": "10+2", "admission_year": "2026-27"},
    ]
    records = aggregator.aggregate_facts(facts)
    assert len(records) == 1
    assert records[0]["combined_record_id"] == "BTECH_CSE_ELIGIBILITY_2026_27"


# 14. Original chunk ID preservation
def test_14_original_chunk_id_preservation(extractor):
    chunk = {
        "chunk_id": "chunk_preserve_1234",
        "record_id": "rec_01",
        "category": "FEE_STRUCTURE",
        "programme": "BTech CSE",
        "source_file": "source_fee.txt",
        "text": "Annual fee is ₹3,27,500."
    }
    facts = extractor.extract_facts_from_chunk(chunk)
    assert len(facts) > 0
    assert facts[0]["original_chunk_id"] == "chunk_preserve_1234"


# 15. Original citation preservation
def test_15_original_citation_preservation(aggregator):
    facts = [{
        "fact_id": "f1",
        "programme_id": "BTECH_CSE",
        "topic": "FEES",
        "fact_type": "annual_total_fee",
        "fact_value": "₹3,27,500",
        "source_filename": "source_fee.txt",
        "source_page": 4,
        "source_section": "Fee Table 1.1",
        "original_chunk_id": "chunk_01",
        "admission_year": "2026-27"
    }]
    records = aggregator.aggregate_facts(facts)
    rec = records[0]
    prov = rec["deduplicated_facts"][0]["source_provenance"][0]
    assert prov["source_filename"] == "source_fee.txt"
    assert prov["source_page"] == 4
    assert prov["source_section"] == "Fee Table 1.1"


# 16. Parent-child context retrieval
def test_16_parent_child_context_expansion():
    parent = {
        "chunk_id": "parent_01",
        "text": "# School of Engineering Policy\nTable 15.1 Approved Fees\nDetailed breakdown of semester and development charges."
    }
    child = {
        "chunk_id": "child_01",
        "parent_chunk_id": "parent_01",
        "text": "Detailed breakdown of semester and development charges."
    }
    manager = ParentChildContextManager([parent])
    exp = manager.expand_context(child)
    assert exp["has_parent"] is True
    assert "[Broader Parent Context]" in exp["expanded_context_text"]


# 17. Multi-source retrieval
def test_17_multi_source_retrieval(aggregator):
    facts = [
        {"fact_id": "f1", "programme_id": "BTECH_CSE", "topic": "ELIGIBILITY", "fact_type": "academic_qualification", "fact_value": "10+2", "source_filename": "src_1.txt", "admission_year": "2026-27"},
        {"fact_id": "f2", "programme_id": "BTECH_CSE", "topic": "ELIGIBILITY", "fact_type": "seat_intake", "fact_value": "400", "source_filename": "src_2.txt", "admission_year": "2026-27"}
    ]
    records = aggregator.aggregate_facts(facts)
    rec = records[0]
    assert len(rec["contributing_sources"]) >= 2


# 18. Unresolved conflict presentation
def test_18_unresolved_conflict_presentation(conflict_engine):
    combined_record = {
        "programme_id": "CUSTOM_PROG",
        "programme_name": "Custom Programme",
        "school": "General",
        "topic": "FEES",
        "admission_year": "2026-27",
        "contributing_sources": ["doc_a.txt", "doc_b.txt"],
        "conflicts": [{
            "fact_type": "annual_total_fee",
            "explanation": "Different fees found",
            "conflicting_values": [{"value": "₹1,00,000", "sources": ["doc_a.txt"]}, {"value": "₹2,00,000", "sources": ["doc_b.txt"]}]
        }]
    }
    conflicts = conflict_engine.analyze_combined_records([combined_record])
    assert len(conflicts) == 1
    assert conflicts[0]["resolution_status"] == "CONFLICT_UNRESOLVED"
    assert conflicts[0]["manual_review_required"] is True


# 19. Historical policy handling
def test_19_historical_policy_supersession(conflict_engine):
    combined_record = {
        "programme_id": "BTECH_CSE",
        "programme_name": "BTech CSE",
        "school": "SOET",
        "topic": "FEES",
        "admission_year": "2026-27",
        "contributing_sources": ["source_policy_soet.txt", "source_fee_structure_main.txt"],
        "conflicts": [{
            "fact_type": "annual_total_fee",
            "explanation": "Conflicting fees",
            "conflicting_values": [{"value": "₹2,95,000", "sources": ["source_policy_soet.txt"]}, {"value": "₹3,27,500", "sources": ["source_fee_structure_main.txt"]}]
        }]
    }
    conflicts = conflict_engine.analyze_combined_records([combined_record])
    assert len(conflicts) == 1
    assert conflicts[0]["resolution_status"] == "SUPERSEDED"
    assert "3,27,500" in conflicts[0]["authoritative_value"]


# 20. Unsupported fact rejection
def test_20_unsupported_fact_rejection(resolver):
    # Nonsense string returns UNKNOWN_REVIEW_REQUIRED
    pid, conf, _ = resolver.resolve("XYZ Nonexistent Quantum Magic Course 999")
    assert pid == "UNKNOWN_REVIEW_REQUIRED"
    assert conf == 0.0
