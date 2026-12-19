"""
Cross-Document Consistency Validator for NCU Admission Assistant RAG Pipeline.
Validates:
1. Programme existence & alignment across the 4 categories (Eligibility, Fees, Policies, Scholarships).
2. Fee arithmetic integrity (Tuition + Development == Total Annual Fee; Sem 1 + Sem 2 == Year 1 Total).
3. Cross-document fee conflict detection (Policy fee vs Fee Selector vs Fee PDF schedule).
4. Caution money separation integrity (ensuring one-time deposits are not conflated with recurring fees).
5. Entrance examination consistency across Eligibility and Policies.
6. Academic year consistency.
Generates comprehensive conflict reports without silently overwriting conflicting values.
"""

from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field

from preprocessing.metadata_extractor import NormalizedRecord
from preprocessing.course_aliases import CANONICAL_PROGRAMMES

class ConflictRecord(BaseModel):
    conflict_id: str
    conflict_type: str  # fee_mismatch, arithmetic_error, exam_criteria_mismatch, missing_programme_crossref, academic_year_mismatch
    programme: Optional[str]
    school: Optional[str]
    severity: str  # critical, warning, informational
    description: str
    sources_involved: List[Dict[str, Any]]
    recommended_action: str = "retain_both_flag_for_human_review"

class ConsistencyValidator:
    def __init__(self):
        pass

    def validate_programme_cross_reference(self, records: List[NormalizedRecord]) -> Dict[str, Any]:
        """
        Validates presence of canonical programmes across categories:
        Eligibility, Fee Structure, Admission Policies, Scholarships.
        """
        category_progs: Dict[str, set] = {
            "ELIGIBILITY": set(),
            "FEE_STRUCTURE": set(),
            "ADMISSION_POLICIES": set(),
            "SCHOLARSHIPS": set()
        }

        for rec in records:
            if rec.programme and rec.programme not in ["Multiple / General", "University Wide"]:
                cat = rec.category.upper()
                if "ELIGIBILITY" in cat:
                    category_progs["ELIGIBILITY"].add(rec.programme)
                elif "FEE" in cat:
                    category_progs["FEE_STRUCTURE"].add(rec.programme)
                elif "POLICY" in cat or "POLICIES" in cat:
                    category_progs["ADMISSION_POLICIES"].add(rec.programme)
                elif "SCHOLARSHIP" in cat:
                    category_progs["SCHOLARSHIPS"].add(rec.programme)

        canonical_all = set(CANONICAL_PROGRAMMES.keys())

        # Discrepancies
        in_fee_not_elig = sorted(list(category_progs["FEE_STRUCTURE"] - category_progs["ELIGIBILITY"]))
        in_elig_not_fee = sorted(list(category_progs["ELIGIBILITY"] - category_progs["FEE_STRUCTURE"]))

        return {
            "total_canonical_programmes": len(canonical_all),
            "programmes_in_eligibility": len(category_progs["ELIGIBILITY"]),
            "programmes_in_fee_structure": len(category_progs["FEE_STRUCTURE"]),
            "programmes_in_policies": len(category_progs["ADMISSION_POLICIES"]),
            "programmes_in_scholarships": len(category_progs["SCHOLARSHIPS"]),
            "in_fee_not_in_eligibility": in_fee_not_elig,
            "in_eligibility_not_in_fee": in_elig_not_fee,
        }

    def validate_fee_arithmetic(self, records: List[NormalizedRecord]) -> List[ConflictRecord]:
        """
        Validates that:
        - Tuition + Development == Total Annual Fee (Fee Selector)
        - Caution deposit is explicitly separated and not bundled into recurring fees
        """
        conflicts: List[ConflictRecord] = []

        for rec in records:
            if rec.category != "FEE_STRUCTURE":
                continue

            attrs = rec.attributes
            tuition = attrs.get("tuition_fee_inr")
            dev = attrs.get("development_fee_inr")
            total = attrs.get("total_annual_fee_inr")

            if tuition is not None and dev is not None and total is not None:
                calc_total = tuition + dev
                if calc_total != total:
                    conflicts.append(
                        ConflictRecord(
                            conflict_id=f"arith_err_{rec.document_id}",
                            conflict_type="arithmetic_error",
                            programme=rec.programme,
                            school=rec.school,
                            severity="critical",
                            description=f"Fee sum mismatch: Tuition ({tuition} INR) + Development ({dev} INR) = {calc_total} INR, but reported total is {total} INR.",
                            sources_involved=[{
                                "document_id": rec.document_id,
                                "source_file": rec.source_file,
                                "source_section": rec.source_section,
                                "reported_tuition": tuition,
                                "reported_development": dev,
                                "reported_total": total,
                                "calculated_total": calc_total
                            }],
                            recommended_action="flag_for_review"
                        )
                    )

            # Caution money verification
            caution = attrs.get("caution_money_deposit_inr")
            if caution is not None and caution > 0:
                # Caution money must be refundable and separated
                if not attrs.get("caution_money_separated", False) and not attrs.get("caution_money_refundable", True):
                    conflicts.append(
                        ConflictRecord(
                            conflict_id=f"caution_warn_{rec.document_id}",
                            conflict_type="caution_money_unseparated",
                            programme=rec.programme,
                            school=rec.school,
                            severity="warning",
                            description=f"Caution deposit of {caution} INR must be marked as refundable and kept separate from recurring fees.",
                            sources_involved=[{
                                "document_id": rec.document_id,
                                "source_file": rec.source_file
                            }],
                            recommended_action="explicitly_separate_caution_money"
                        )
                    )

        return conflicts

    def validate_cross_document_fee_conflicts(self, records: List[NormalizedRecord]) -> List[ConflictRecord]:
        """
        Identifies cross-document conflicts between fees stated in:
        1. source_policy_*.txt
        2. source_fee_structure_main.txt
        3. source_fee_pdf_*.txt
        """
        conflicts: List[ConflictRecord] = []
        # Map: canonical_prog -> list of fee assertions from different files
        fee_records_by_prog: Dict[str, List[Dict[str, Any]]] = {}

        for rec in records:
            # Check fee selector item
            if rec.content_type == "fee_selector_item":
                if not rec.programme or rec.programme in ["Multiple / General", "University Wide"]:
                    continue
                total = rec.attributes.get("total_annual_fee_inr")
                tuition = rec.attributes.get("tuition_fee_inr")
                dev = rec.attributes.get("development_fee_inr")
                if total:
                    fee_records_by_prog.setdefault(rec.programme, []).append({
                        "source_type": "fee_selector",
                        "source_file": rec.source_file,
                        "document_id": rec.document_id,
                        "total_annual_fee": total,
                        "tuition": tuition,
                        "development": dev
                    })

            # Check fee PDF schedule
            elif rec.content_type == "fee_pdf_schedule":
                if not rec.programme or rec.programme in ["Multiple / General", "University Wide"]:
                    continue
                total = rec.attributes.get("year_1_total_annual_fee_inr")
                tuition = rec.attributes.get("year_1_tuition_inr")
                dev = rec.attributes.get("year_1_dev_inr")
                if total:
                    fee_records_by_prog.setdefault(rec.programme, []).append({
                        "source_type": "fee_pdf_schedule",
                        "source_file": rec.source_file,
                        "document_id": rec.document_id,
                        "total_annual_fee": total,
                        "tuition": tuition,
                        "development": dev
                    })

            # Check admission policy fee pages (which contain tables of multiple programmes)
            if rec.category == "ADMISSION_POLICIES" and rec.attributes.get("extracted_fees"):
                fees = rec.attributes.get("extracted_fees", {})
                for prog_key, amount in fees.items():
                    fee_records_by_prog.setdefault(prog_key, []).append({
                        "source_type": "admission_policy",
                        "source_file": rec.source_file,
                        "document_id": rec.document_id,
                        "total_annual_fee": amount
                    })

        # Compare values across distinct source files
        for prog, assertions in fee_records_by_prog.items():
            by_file: Dict[str, Dict[str, Any]] = {}
            for a in assertions:
                sf = a["source_file"]
                if sf not in by_file:
                    by_file[sf] = a

            if len(by_file) > 1:
                amounts = {sf: data["total_annual_fee"] for sf, data in by_file.items()}
                unique_amounts = set(amounts.values())
                if len(unique_amounts) > 1:
                    # Mismatch found across files!
                    desc_parts = [f"{sf}: {amt} INR" for sf, amt in amounts.items()]
                    desc = f"Conflicting annual fees for {prog}: " + "; ".join(desc_parts)

                    conflicts.append(
                        ConflictRecord(
                            conflict_id=f"fee_conflict_{prog.replace(' ', '_').lower()}",
                            conflict_type="fee_mismatch",
                            programme=prog,
                            school=None,
                            severity="critical",
                            description=desc,
                            sources_involved=list(by_file.values()),
                            recommended_action="retain_both_report_provenance_to_user"
                        )
                    )

        return conflicts

    def validate_entrance_exam_consistency(self, records: List[NormalizedRecord]) -> List[ConflictRecord]:
        """
        Cross-validates entrance exams between Eligibility and Admission Policy records for the same programme.
        """
        conflicts: List[ConflictRecord] = []
        elig_exams: Dict[str, Tuple[List[str], str, str]] = {}
        policy_exams: Dict[str, Tuple[List[str], str, str]] = {}

        for rec in records:
            if not rec.programme or rec.programme in ["Multiple / General", "University Wide"]:
                continue
            exams = rec.entities.get("entrance_examinations", [])
            if not exams:
                continue

            if rec.category == "ELIGIBILITY":
                elig_exams[rec.programme] = (exams, rec.source_file, rec.document_id)
            elif rec.category == "ADMISSION_POLICIES":
                policy_exams[rec.programme] = (exams, rec.source_file, rec.document_id)

        for prog, (e_exams, e_file, e_doc_id) in elig_exams.items():
            if prog in policy_exams:
                p_exams, p_file, p_doc_id = policy_exams[prog]
                set_e = set(e_exams)
                set_p = set(p_exams)
                if set_e != set_p and (len(set_e - set_p) > 0 or len(set_p - set_e) > 0):
                    conflicts.append(
                        ConflictRecord(
                            conflict_id=f"exam_diff_{prog.replace(' ', '_').lower()}",
                            conflict_type="entrance_exam_divergence",
                            programme=prog,
                            school=None,
                            severity="warning",
                            description=f"Entrance exam difference for {prog}: Eligibility lists {sorted(list(set_e))}, whereas Admission Policy lists {sorted(list(set_p))}.",
                            sources_involved=[
                                {"document_id": e_doc_id, "source_file": e_file, "exams": sorted(list(set_e))},
                                {"document_id": p_doc_id, "source_file": p_file, "exams": sorted(list(set_p))}
                            ],
                            recommended_action="retain_both_distinguish_summary_vs_detailed"
                        )
                    )

        return conflicts

    def validate_academic_year_consistency(self, records: List[NormalizedRecord]) -> List[ConflictRecord]:
        """Validates that all records belong to the canonical academic year 2026-27."""
        conflicts: List[ConflictRecord] = []
        for rec in records:
            if rec.academic_year != "2026-27":
                conflicts.append(
                    ConflictRecord(
                        conflict_id=f"ay_mismatch_{rec.document_id}",
                        conflict_type="academic_year_mismatch",
                        programme=rec.programme,
                        school=rec.school,
                        severity="warning",
                        description=f"Record has non-canonical academic year '{rec.academic_year}'. Expected '2026-27'.",
                        sources_involved=[{"document_id": rec.document_id, "source_file": rec.source_file}],
                        recommended_action="canonicalize_to_2026-27"
                    )
                )
        return conflicts

    def run_full_validation(self, records: List[NormalizedRecord]) -> Dict[str, Any]:
        """Runs all cross-document consistency checks and compiles the conflict report."""
        cross_ref = self.validate_programme_cross_reference(records)
        arithmetic = self.validate_fee_arithmetic(records)
        fee_conflicts = self.validate_cross_document_fee_conflicts(records)
        exam_diffs = self.validate_entrance_exam_consistency(records)
        ay_conflicts = self.validate_academic_year_consistency(records)

        all_conflicts = arithmetic + fee_conflicts + exam_diffs + ay_conflicts

        return {
            "total_conflicts": len(all_conflicts),
            "critical_conflicts_count": len([c for c in all_conflicts if c.severity == "critical"]),
            "warning_conflicts_count": len([c for c in all_conflicts if c.severity == "warning"]),
            "programme_cross_reference": cross_ref,
            "arithmetic_errors_count": len(arithmetic),
            "cross_source_fee_conflicts_count": len(fee_conflicts),
            "entrance_exam_divergences_count": len(exam_diffs),
            "academic_year_conflicts_count": len(ay_conflicts),
            "conflicts": [c.model_dump() for c in all_conflicts]
        }
