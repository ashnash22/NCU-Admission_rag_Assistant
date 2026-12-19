"""
Quality Checker for NCU Admission Assistant RAG Pipeline.
Implements rigorous, deterministic, rule-based quality validation:
- Empty document/section detection
- Missing metadata checks
- Invalid currency format and negative amounts
- Invalid percentage ranges (e.g. min > max, outside 0-100%)
- Missing programme names
- Remaining broken sentences or hyphen breaks
- Unhandled ligatures or encoding artifacts
- Duplicate records presence
- Unresolved cross-document conflicts
- Inconsistent academic years
Calculates measurable, transparent Quality Scores (0 to 100) with line-by-line deduction breakdowns.
"""

import re
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field

from preprocessing.metadata_extractor import NormalizedRecord

class RecordQualityResult(BaseModel):
    document_id: str
    source_file: str
    category: str
    programme: Optional[str]
    quality_score: float
    status: str  # PASSED, NEEDS_ATTENTION, FAILED
    checks_passed: List[str]
    checks_failed: List[str]
    deductions: Dict[str, float]
    details: Dict[str, Any] = Field(default_factory=dict)

class QualityReport(BaseModel):
    overall_quality_score: float
    category_scores: Dict[str, float]
    total_records_checked: int
    passed_count: int
    needs_attention_count: int
    failed_count: int
    summary_metrics: Dict[str, Any]
    record_results: List[RecordQualityResult]

class QualityChecker:
    def __init__(self):
        # Unhandled ligature pattern
        self.ligature_pattern = re.compile(r"[ﬀﬁﬂﬃﬄﬅﬆ]")
        # Broken sentence pattern: line ending without punctuation followed by lowercase
        self.broken_sentence_pattern = re.compile(r"[a-z0-9,]\n[a-z]")

    def check_record(
        self,
        record: NormalizedRecord,
        known_conflicts: List[str],
        known_duplicates: List[str]
    ) -> RecordQualityResult:
        score = 100.0
        deductions: Dict[str, float] = {}
        passed: List[str] = []
        failed: List[str] = []

        # 1. Empty Content Check
        if not record.normalized_content or not record.normalized_content.strip():
            deductions["empty_content"] = 40.0
            score -= 40.0
            failed.append("Content is empty")
        elif len(record.normalized_content.strip()) < 30:
            deductions["content_too_short"] = 15.0
            score -= 15.0
            failed.append("Content length is below 30 characters")
        else:
            passed.append("Non-empty meaningful content")

        # 2. Metadata Completeness Check
        missing_meta = []
        if not record.university:
            missing_meta.append("university")
        if not record.academic_year:
            missing_meta.append("academic_year")
        if not record.source_file:
            missing_meta.append("source_file")
        if not record.source_section:
            missing_meta.append("source_section")
        if not record.category:
            missing_meta.append("category")

        if missing_meta:
            deduct = len(missing_meta) * 10.0
            deductions["missing_metadata"] = deduct
            score -= deduct
            failed.append(f"Missing metadata fields: {', '.join(missing_meta)}")
        else:
            passed.append("Core metadata complete")

        # 3. Programme Name Check
        if record.content_type in ["eligibility_rule", "fee_selector_item", "fee_pdf_schedule"]:
            if not record.programme or record.programme in ["Multiple / General", "University Wide", None]:
                deductions["missing_programme_name"] = 10.0
                score -= 10.0
                failed.append("Programme-level record missing specific programme name")
            else:
                passed.append("Valid canonical programme name")
        else:
            passed.append("Programme designation appropriate for content type")

        # 4. Academic Year Consistency Check
        if record.academic_year != "2026-27":
            deductions["inconsistent_academic_year"] = 10.0
            score -= 10.0
            failed.append(f"Inconsistent academic year: '{record.academic_year}' (expected 2026-27)")
        else:
            passed.append("Canonical academic year 2026-27 verified")

        # 5. Currency & Numerical Values Check
        attrs = record.attributes
        has_invalid_currency = False
        for fee_key in ["tuition_fee_inr", "development_fee_inr", "total_annual_fee_inr", "year_1_total_annual_fee_inr"]:
            val = attrs.get(fee_key)
            if val is not None:
                if not isinstance(val, (int, float)) or val < 0:
                    has_invalid_currency = True
                    break
        if has_invalid_currency:
            deductions["invalid_currency_value"] = 15.0
            score -= 15.0
            failed.append("Negative or non-numeric currency value detected")
        else:
            passed.append("Valid currency amounts")

        # 6. Percentage Ranges Check (Scholarships)
        score_ranges = attrs.get("score_ranges", [])
        invalid_range = False
        for sr in score_ranges:
            m = re.match(r"(\d+(?:\.\d+)?)%-(\d+(?:\.\d+)?)%", sr)
            if m:
                low = float(m.group(1))
                high = float(m.group(2))
                if low > high or low < 0 or high > 100:
                    invalid_range = True
                    break
        if invalid_range:
            deductions["invalid_percentage_range"] = 15.0
            score -= 15.0
            failed.append("Invalid percentage range (min > max or outside 0-100%)")
        else:
            passed.append("Percentage ranges valid and precise")

        # 7. Unhandled Ligatures Check
        if self.ligature_pattern.search(record.normalized_content):
            deductions["unhandled_ligature"] = 5.0
            score -= 5.0
            failed.append("Unhandled typographic ligature detected")
        else:
            passed.append("No unhandled ligatures")

        # 8. Broken Sentence Residue Check
        # Check for obvious unmerged lowercase starts
        if self.broken_sentence_pattern.search(record.normalized_content):
            deductions["broken_sentences_residue"] = 5.0
            score -= 5.0
            failed.append("Potential broken sentence line-break residue")
        else:
            passed.append("Sentence integrity maintained")

        # 9. Duplicate Penalty Check
        if record.document_id in known_duplicates:
            deductions["near_duplicate_penalty"] = 3.0
            score -= 3.0
            failed.append("Record identified as part of shared institutional or near-duplicate clause")
        else:
            passed.append("No duplicate redundancy")

        # 10. Cross-Document Conflict Check
        if record.programme and record.programme in known_conflicts:
            deductions["cross_source_conflict_warning"] = 5.0
            score -= 5.0
            failed.append(f"Programme '{record.programme}' has cross-document fee or criteria discrepancy across sources")
        else:
            passed.append("Cross-document consistency aligned")

        score = max(0.0, min(100.0, score))
        score = round(score, 1)

        if score >= 90.0:
            status = "PASSED"
        elif score >= 70.0:
            status = "NEEDS_ATTENTION"
        else:
            status = "FAILED"

        return RecordQualityResult(
            document_id=record.document_id,
            source_file=record.source_file,
            category=record.category,
            programme=record.programme,
            quality_score=score,
            status=status,
            checks_passed=passed,
            checks_failed=failed,
            deductions=deductions
        )

    def evaluate_dataset(
        self,
        records: List[NormalizedRecord],
        conflict_report: Dict[str, Any],
        duplicate_report: Dict[str, Any]
    ) -> QualityReport:
        # Collect programme names with conflicts
        conflicted_progs = set()
        for c in conflict_report.get("conflicts", []):
            if c.get("programme"):
                conflicted_progs.add(c["programme"])

        # Collect doc IDs with duplicate flags
        duplicate_doc_ids = set()
        for cand in duplicate_report.get("candidates", []):
            duplicate_doc_ids.add(cand.get("doc_id_1"))
            duplicate_doc_ids.add(cand.get("doc_id_2"))

        results: List[RecordQualityResult] = []
        cat_scores: Dict[str, List[float]] = {}

        for rec in records:
            res = self.check_record(rec, list(conflicted_progs), list(duplicate_doc_ids))
            results.append(res)
            cat_scores.setdefault(rec.category, []).append(res.quality_score)

        category_avg: Dict[str, float] = {}
        for cat, scs in cat_scores.items():
            category_avg[cat] = round(sum(scs) / len(scs), 1) if scs else 0.0

        all_scores = [r.quality_score for r in results]
        overall_avg = round(sum(all_scores) / len(all_scores), 1) if all_scores else 0.0

        passed_c = sum(1 for r in results if r.status == "PASSED")
        attn_c = sum(1 for r in results if r.status == "NEEDS_ATTENTION")
        failed_c = sum(1 for r in results if r.status == "FAILED")

        summary = {
            "total_records": len(records),
            "cleanliness_ratio": f"{round((passed_c / len(records)) * 100, 1)}%",
            "failed_ratio": f"{round((failed_c / len(records)) * 100, 1)}%",
            "critical_conflicts": conflict_report.get("critical_conflicts_count", 0),
            "duplicate_candidates": duplicate_report.get("total_candidates", 0),
            "empty_records_count": sum(1 for r in results if "empty_content" in r.deductions)
        }

        return QualityReport(
            overall_quality_score=overall_avg,
            category_scores=category_avg,
            total_records_checked=len(records),
            passed_count=passed_c,
            needs_attention_count=attn_c,
            failed_count=failed_c,
            summary_metrics=summary,
            record_results=results
        )

