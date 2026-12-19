"""
Tests for Test 13 & 14: Duplicate content across sources and distinct academic years.
"""

from ingestion.deduplication import CrossSourceAuditor


def test_duplicate_content_across_sources():
    """Test 13: Detect exact duplicate passages across different sources."""
    auditor = CrossSourceAuditor()

    docs = [
        {
            "doc_id": "brochure_cse.pdf",
            "text": "The NorthCap University offers world class education with experienced faculty members.\n\nStudents must complete registration by the stipulated deadline."
        },
        {
            "doc_id": "policy_soet.pdf",
            "text": "Admissions are governed by the university academic regulations.\n\nStudents must complete registration by the stipulated deadline."
        }
    ]

    report = auditor.find_duplicate_passages(docs)
    assert report["exact_duplicate_count"] == 1
    dup = report["duplicates"][0]
    assert "Students must complete registration" in dup["sample_text"]
    assert "brochure_cse.pdf" in dup["occurrences"]
    assert "policy_soet.pdf" in dup["occurrences"]


def test_different_academic_years_remain_distinct_and_conflicts_flagged():
    """
    Test 14: Different academic years are kept distinct without conflict,
    while conflicting amounts in the SAME year are flagged for review.
    """
    auditor = CrossSourceAuditor()

    # Case A: Same year, conflicting amounts -> conflict detected!
    conflicting_records = [
        {
            "source_id": "src_webpage",
            "programme": "BTech CSE",
            "student_category": "Indian National",
            "fee_component": "Tuition",
            "academic_year": "2026-27",
            "amount_original": "2,62,000",
            "amount_numeric": 262000,
            "source_url": "http://ncuindia.edu/fee"
        },
        {
            "source_id": "src_pdf",
            "programme": "BTech CSE",
            "student_category": "Indian National",
            "fee_component": "Tuition",
            "academic_year": "2026-27",
            "amount_original": "2,75,000",
            "amount_numeric": 275000,
            "source_url": "http://ncuindia.edu/policy.pdf"
        }
    ]

    conflicts = auditor.detect_fee_conflicts(conflicting_records)
    assert len(conflicts) == 1
    assert conflicts[0]["disposition"] == "MANUAL_REVIEW_REQUIRED"
    assert 262000 in conflicts[0]["conflicting_amounts"]
    assert 275000 in conflicts[0]["conflicting_amounts"]

    # Case B: Different academic years (e.g. 2025-26 vs 2026-27) -> distinct, no conflict!
    distinct_years = [
        {
            "source_id": "src_prev_year",
            "programme": "BTech CSE",
            "student_category": "Indian National",
            "fee_component": "Tuition",
            "academic_year": "2025-26",
            "amount_original": "2,50,000",
            "amount_numeric": 250000,
            "source_url": "http://ncuindia.edu/old.pdf"
        },
        {
            "source_id": "src_current_year",
            "programme": "BTech CSE",
            "student_category": "Indian National",
            "fee_component": "Tuition",
            "academic_year": "2026-27",
            "amount_original": "2,62,000",
            "amount_numeric": 262000,
            "source_url": "http://ncuindia.edu/new.pdf"
        }
    ]

    conflicts_years = auditor.detect_fee_conflicts(distinct_years)
    assert len(conflicts_years) == 0  # No conflict because years differ!
