"""
Metadata Extractor for NCU Admission Assistant RAG Pipeline.
Segments cleaned text into logical, self-contained records with comprehensive metadata,
canonical entity links, and category-specific attributes.
"""

import re
import logging
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field

from preprocessing.course_aliases import CourseAliasResolver
from preprocessing.entity_normalizer import EntityNormalizer
from preprocessing.text_normalizer import TextNormalizer

logger = logging.getLogger(__name__)

class NormalizedRecord(BaseModel):
    document_id: str
    category: str  # ELIGIBILITY, ADMISSION_POLICIES, FEE_STRUCTURE, SCHOLARSHIPS
    university: str = "The NorthCap University"
    school: Optional[str] = None
    programme: Optional[str] = None
    original_programme_name: Optional[str] = None
    programme_level: Optional[str] = None
    academic_year: str = "2026-27"
    original_academic_year: Optional[str] = None
    source_file: str
    source_section: str
    source_page: Optional[int] = None
    content_type: str
    provenance: str = "extracted_text"
    original_content: str
    normalized_content: str
    validation_status: str = "pending"
    entities: Dict[str, Any] = Field(default_factory=dict)
    attributes: Dict[str, Any] = Field(default_factory=dict)

class MetadataExtractor:
    def __init__(self):
        self.entity_normalizer = EntityNormalizer()
        self.text_normalizer = TextNormalizer()
        self.course_resolver = CourseAliasResolver()

    def extract_records_from_document(
        self,
        category: str,
        source_file: str,
        cleaned_text: str,
        raw_text: str
    ) -> List[NormalizedRecord]:
        """
        Routes the document to category-specific extractor.
        """
        cat_upper = category.upper()
        if "ELIGIBILITY" in cat_upper:
            return self._extract_eligibility(source_file, cleaned_text, raw_text)
        elif "FEE" in cat_upper:
            return self._extract_fee_structure(source_file, cleaned_text, raw_text)
        elif "SCHOLARSHIP" in cat_upper:
            return self._extract_scholarships(source_file, cleaned_text, raw_text)
        elif "POLICY" in cat_upper or "POLICIES" in cat_upper:
            return self._extract_admission_policies(source_file, cleaned_text, raw_text)
        else:
            return self._extract_generic(category, source_file, cleaned_text, raw_text)

    # --------------------------------------------------------------------------
    # 1. ELIGIBILITY EXTRACTOR
    # --------------------------------------------------------------------------
    def _extract_eligibility(
        self, source_file: str, cleaned_text: str, raw_text: str
    ) -> List[NormalizedRecord]:
        records: List[NormalizedRecord] = []
        raw_sections = re.split(r"\n(?=##\s+\d+\.\d+)", raw_text)
        clean_sections = re.split(r"\n(?=##\s+\d+\.\d+)", cleaned_text)

        # Match counts or align
        for idx, clean_sec in enumerate(clean_sections):
            raw_sec = raw_sections[idx] if idx < len(raw_sections) else clean_sec
            clean_sec_str = clean_sec.strip()
            if not clean_sec_str:
                continue

            first_line = clean_sec_str.splitlines()[0]
            if idx == 0 and not first_line.startswith("##"):
                # Preamble metadata record
                rec = NormalizedRecord(
                    document_id=f"eligibility_{source_file[:-4]}_preamble",
                    category="ELIGIBILITY",
                    school="University Wide",
                    programme="Multiple / General",
                    programme_level="All",
                    academic_year="2026-27",
                    original_academic_year="2026-27",
                    source_file=source_file,
                    source_section="Eligibility Overview & Source Metadata",
                    source_page=None,
                    content_type="eligibility_overview",
                    original_content=raw_sec.strip(),
                    normalized_content=clean_sec_str,
                    attributes={"section_type": "preamble"}
                )
                records.append(rec)
                continue

            # Programme section
            title_match = re.search(r"##\s+\d+\.\d+\s+(.*?)(?:–|-|$)", first_line)
            prog_raw_title = title_match.group(1).strip() if title_match else first_line.replace("#", "").strip()

            prog_match = re.search(r"\*\*Programme:\*\*\s*(.*?)(?:  |$|\n)", clean_sec_str)
            raw_prog = prog_match.group(1).strip() if prog_match else prog_raw_title

            school_match = re.search(r"\*\*School:\*\*\s*(.*?)(?:  |$|\n)", clean_sec_str)
            raw_school = school_match.group(1).strip() if school_match else "University Wide"

            level_match = re.search(r"\*\*Programme Level:\*\*\s*(.*?)(?:  |$|\n)", clean_sec_str)
            raw_level = level_match.group(1).strip() if level_match else None

            duration_match = re.search(r"\*\*Duration:\*\*\s*(.*?)(?:  |$|\n)", clean_sec_str)
            duration = duration_match.group(1).strip() if duration_match else None

            min_marks_match = re.search(r"\*\*Minimum Marks:\*\*\s*(.*?)(?:  |$|\n)", clean_sec_str)
            min_marks_str = min_marks_match.group(1).strip() if min_marks_match else "Not specified in the extracted eligibility text."

            summary_exams_match = re.search(r"\*\*Entrance Exams in Extracted Programme Summary:\*\*\s*(.*?)(?:  |$|\n)", clean_sec_str)
            summary_exams_str = summary_exams_match.group(1).strip() if summary_exams_match else ""

            # Normalization
            canonical_prog, prog_info = self.entity_normalizer.normalize_programme(raw_prog)
            if not canonical_prog:
                canonical_prog, prog_info = self.entity_normalizer.normalize_programme(prog_raw_title)
            
            canonical_school = self.entity_normalizer.normalize_school(raw_school)
            if not canonical_school and prog_info:
                canonical_school = prog_info.get("school")

            canonical_level = prog_info.get("level") if prog_info else ("Undergraduate" if "UG" in str(raw_level) else "Postgraduate")

            entrance_exams = self.entity_normalizer.normalize_entrance_exams(clean_sec_str)

            rec_id = f"eligibility_{source_file[:-4]}_{idx:03d}"
            rec = NormalizedRecord(
                document_id=rec_id,
                category="ELIGIBILITY",
                school=canonical_school or raw_school,
                programme=canonical_prog or raw_prog,
                original_programme_name=raw_prog,
                programme_level=canonical_level,
                academic_year="2026-27",
                original_academic_year="2026-27",
                source_file=source_file,
                source_section=first_line.replace("#", "").strip(),
                source_page=None,
                content_type="eligibility_rule",
                original_content=raw_sec.strip(),
                normalized_content=clean_sec_str,
                entities={
                    "entrance_examinations": entrance_exams,
                    "summary_entrance_exams": [e.strip() for e in summary_exams_str.split(",") if e.strip()]
                },
                attributes={
                    "duration": duration,
                    "minimum_marks": min_marks_str,
                    "is_minimum_marks_specified": "not specified" not in min_marks_str.lower(),
                    "has_ncu_test_provision": "NCU Entrance Test" in entrance_exams or "ncu" in clean_sec_str.lower()
                }
            )
            records.append(rec)

        return records

    # --------------------------------------------------------------------------
    # 2. FEE STRUCTURE EXTRACTOR
    # --------------------------------------------------------------------------
    def _extract_fee_structure(
        self, source_file: str, cleaned_text: str, raw_text: str
    ) -> List[NormalizedRecord]:
        records: List[NormalizedRecord] = []

        if "main" in source_file.lower():
            # source_fee_structure_main.txt (programme selector)
            raw_sections = re.split(r"\n(?=###\s+\d+\.\d+)", raw_text)
            clean_sections = re.split(r"\n(?=###\s+\d+\.\d+)", cleaned_text)

            for idx, clean_sec in enumerate(clean_sections):
                raw_sec = raw_sections[idx] if idx < len(raw_sections) else clean_sec
                clean_sec_str = clean_sec.strip()
                if not clean_sec_str:
                    continue

                first_line = clean_sec_str.splitlines()[0]
                if idx == 0 and not first_line.startswith("###"):
                    # Preamble and calculation rules
                    rec = NormalizedRecord(
                        document_id=f"fee_{source_file[:-4]}_preamble",
                        category="FEE_STRUCTURE",
                        school="University Wide",
                        programme="Multiple / General",
                        programme_level="All",
                        academic_year="2026-27",
                        original_academic_year="2026-27",
                        source_file=source_file,
                        source_section="Fee Calculation Rules and Index",
                        source_page=None,
                        content_type="fee_calculation_rule",
                        original_content=raw_sec.strip(),
                        normalized_content=clean_sec_str,
                        attributes={"section_type": "preamble", "verification_rule": "Tuition + Development = Total Annual Fee"}
                    )
                    records.append(rec)
                    continue

                title = first_line.replace("#", "").strip()
                prog_name_match = re.search(r"###\s+\d+\.\d+\s+(.*)", first_line)
                raw_prog_title = prog_name_match.group(1).strip() if prog_name_match else title

                school_match = re.search(r"\*\*School:\*\*\s*(.*?)(?:  |$|\n)", clean_sec_str)
                raw_school = school_match.group(1).strip() if school_match else None

                src_name_match = re.search(r"\*\*Programme Name in Source:\*\*\s*(.*?)(?:  |$|\n)", clean_sec_str)
                src_name = src_name_match.group(1).strip() if src_name_match else raw_prog_title

                # Extract fee values
                # - The annual tuition fee ... is INR 2,62,000.
                tuition_match = re.search(r"annual tuition fee.*?is\s+([^\.\n]+)", clean_sec_str, re.I)
                dev_match = re.search(r"annual development fee.*?is\s+([^\.\n]+)", clean_sec_str, re.I)
                total_match = re.search(r"total annual fee.*?is\s+([^\.\n]+)", clean_sec_str, re.I)
                nri_match = re.search(r"annual NRI/International fee.*?is\s+([^\.\n]+)", clean_sec_str, re.I)

                tuition_data = self.text_normalizer.parse_currency(tuition_match.group(1)) if tuition_match else None
                dev_data = self.text_normalizer.parse_currency(dev_match.group(1)) if dev_match else None
                total_data = self.text_normalizer.parse_currency(total_match.group(1)) if total_match else None
                nri_data = self.text_normalizer.parse_currency(nri_match.group(1)) if nri_match else None

                # Arithmetic check
                arithmetic_valid = False
                if tuition_data and dev_data and total_data:
                    calc_total = tuition_data["amount"] + dev_data["amount"]
                    arithmetic_valid = (calc_total == total_data["amount"])

                canonical_prog, prog_info = self.entity_normalizer.normalize_programme(src_name)
                if not canonical_prog:
                    canonical_prog, prog_info = self.entity_normalizer.normalize_programme(raw_prog_title)
                canonical_school = self.entity_normalizer.normalize_school(raw_school or (prog_info.get("school") if prog_info else None))

                rec_id = f"fee_selector_{source_file[:-4]}_{idx:03d}"
                rec = NormalizedRecord(
                    document_id=rec_id,
                    category="FEE_STRUCTURE",
                    school=canonical_school or raw_school,
                    programme=canonical_prog or raw_prog_title,
                    original_programme_name=src_name,
                    programme_level=prog_info.get("level") if prog_info else None,
                    academic_year="2026-27",
                    original_academic_year="2026-27",
                    source_file=source_file,
                    source_section=title,
                    source_page=None,
                    content_type="fee_selector_item",
                    original_content=raw_sec.strip(),
                    normalized_content=clean_sec_str,
                    attributes={
                        "tuition_fee_inr": tuition_data["amount"] if tuition_data else None,
                        "development_fee_inr": dev_data["amount"] if dev_data else None,
                        "total_annual_fee_inr": total_data["amount"] if total_data else None,
                        "nri_annual_fee_inr": nri_data["amount"] if nri_data else None,
                        "currency": "INR",
                        "fee_period": "Annual",
                        "arithmetic_verified": arithmetic_valid
                    }
                )
                records.append(rec)

        else:
            # source_fee_pdf_*.txt (detailed school schedules)
            # Detect whether programmes are level 1 '# 1.' or level 2 '## 1.'
            has_h1_prog = bool(re.search(r"\n#\s+\d+\.\s+", cleaned_text))
            split_pat = r"\n(?=#\s+\d+\.\s+)" if has_h1_prog else r"\n(?=##\s+\d+\.\s+)"
            
            raw_sections = re.split(split_pat, raw_text)
            clean_sections = re.split(split_pat, cleaned_text)

            for idx, clean_sec in enumerate(clean_sections):
                raw_sec = raw_sections[idx] if idx < len(raw_sections) else clean_sec
                clean_sec_str = clean_sec.strip()
                if not clean_sec_str:
                    continue

                first_line = clean_sec_str.splitlines()[0]
                if idx == 0 and not re.match(r"^#{1,2}\s+\d+\.", first_line):
                    # Metadata preamble
                    rec = NormalizedRecord(
                        document_id=f"fee_pdf_{source_file[:-4]}_preamble",
                        category="FEE_STRUCTURE",
                        school=self._detect_school_from_filename(source_file),
                        programme="Multiple / General",
                        academic_year="2026-27",
                        source_file=source_file,
                        source_section="Fee Schedule Overview",
                        source_page=1,
                        content_type="fee_schedule_overview",
                        original_content=raw_sec.strip(),
                        normalized_content=clean_sec_str,
                        attributes={"section_type": "preamble"}
                    )
                    records.append(rec)
                    continue

                title = first_line.replace("#", "").strip()
                prog_name_match = re.search(r"^\d+\.\s+(.*?)(?:\s*–|\s*-|$)", title)
                prog_raw = prog_name_match.group(1).strip() if prog_name_match else title

                canonical_prog, prog_info = self.entity_normalizer.normalize_programme(prog_raw)
                canonical_school = self.entity_normalizer.normalize_school(
                    prog_info.get("school") if prog_info else self._detect_school_from_filename(source_file)
                )

                # Page number
                page_match = re.search(r"\*\*Source Page:\*\*\s*(\d+)", clean_sec_str)
                page_num = int(page_match.group(1)) if page_match else None

                # Extract semester 1 / semester 2 / annual total / caution deposit
                sem1_tuition = re.search(r"tuition fee for Semester 1(?: of Year 1)?.*?is\s+([^\.\n]+)", clean_sec_str, re.I)
                sem2_tuition = re.search(r"tuition fee for Semester 2(?: of Year 1)?.*?is\s+([^\.\n]+)", clean_sec_str, re.I)
                sem1_dev = re.search(r"development fee for Semester 1(?: of Year 1)?.*?is\s+([^\.\n]+)", clean_sec_str, re.I)
                sem2_dev = re.search(r"development fee for Semester 2(?: of Year 1)?.*?is\s+([^\.\n]+)", clean_sec_str, re.I)
                caution_match = re.search(r"caution money.*?is\s+([^\.\n]+)", clean_sec_str, re.I)
                annual_y1 = re.search(r"total fee for Year 1.*?is\s+([^\.\n]+)", clean_sec_str, re.I)

                sem1_t_data = self.text_normalizer.parse_currency(sem1_tuition.group(1)) if sem1_tuition else None
                sem2_t_data = self.text_normalizer.parse_currency(sem2_tuition.group(1)) if sem2_tuition else None
                sem1_d_data = self.text_normalizer.parse_currency(sem1_dev.group(1)) if sem1_dev else None
                sem2_d_data = self.text_normalizer.parse_currency(sem2_dev.group(1)) if sem2_dev else None
                caution_data = self.text_normalizer.parse_currency(caution_match.group(1)) if caution_match else None
                annual_data = self.text_normalizer.parse_currency(annual_y1.group(1)) if annual_y1 else None

                # Calculate Year 1 total tuition and dev
                y1_tuition = (sem1_t_data["amount"] + sem2_t_data["amount"]) if (sem1_t_data and sem2_t_data) else None
                y1_dev = (sem1_d_data["amount"] + sem2_d_data["amount"]) if (sem1_d_data and sem2_d_data) else None
                y1_calc_total = (y1_tuition + y1_dev) if (y1_tuition is not None and y1_dev is not None) else None

                rec_id = f"fee_pdf_{source_file[:-4]}_{idx:03d}"
                rec = NormalizedRecord(
                    document_id=rec_id,
                    category="FEE_STRUCTURE",
                    school=canonical_school,
                    programme=canonical_prog or prog_raw,
                    original_programme_name=prog_raw,
                    programme_level=prog_info.get("level") if prog_info else None,
                    academic_year="2026-27",
                    original_academic_year="2026-27",
                    source_file=source_file,
                    source_section=title,
                    source_page=page_num,
                    content_type="fee_pdf_schedule",
                    original_content=raw_sec.strip(),
                    normalized_content=clean_sec_str,
                    attributes={
                        "semester_1_tuition_inr": sem1_t_data["amount"] if sem1_t_data else None,
                        "semester_2_tuition_inr": sem2_t_data["amount"] if sem2_t_data else None,
                        "semester_1_dev_inr": sem1_d_data["amount"] if sem1_d_data else None,
                        "semester_2_dev_inr": sem2_d_data["amount"] if sem2_d_data else None,
                        "year_1_tuition_inr": y1_tuition,
                        "year_1_dev_inr": y1_dev,
                        "year_1_total_annual_fee_inr": annual_data["amount"] if annual_data else y1_calc_total,
                        "caution_money_deposit_inr": caution_data["amount"] if caution_data else 10000,
                        "caution_money_refundable": True,
                        "caution_money_separated": True,
                        "currency": "INR"
                    }
                )
                records.append(rec)

        return records

    def _detect_school_from_filename(self, filename: str) -> str:
        fn = filename.lower()
        if "soet" in fn:
            return "School of Engineering and Technology"
        elif "sob" in fn:
            return "School of Business"
        elif "sol" in fn:
            return "School of Law"
        elif "cme" in fn:
            return "Centre for Multidisciplinary Education"
        elif "som" in fn:
            return "School of Management and Liberal Studies"
        elif "phd" in fn:
            return "University Wide"
        return "University Wide"

    # --------------------------------------------------------------------------
    # 3. SCHOLARSHIPS EXTRACTOR
    # --------------------------------------------------------------------------
    def _extract_scholarships(
        self, source_file: str, cleaned_text: str, raw_text: str
    ) -> List[NormalizedRecord]:
        records: List[NormalizedRecord] = []
        raw_sections = re.split(r"\n(?=#\s+SECTION\s+\d+:)", raw_text)
        clean_sections = re.split(r"\n(?=#\s+SECTION\s+\d+:)", cleaned_text)

        for sec_idx, clean_sec in enumerate(clean_sections):
            raw_sec = raw_sections[sec_idx] if sec_idx < len(raw_sections) else clean_sec
            clean_sec_str = clean_sec.strip()
            if not clean_sec_str:
                continue

            first_line = clean_sec_str.splitlines()[0]
            if sec_idx == 0 and not first_line.startswith("# SECTION"):
                # Preamble metadata
                rec = NormalizedRecord(
                    document_id=f"scholarship_{source_file[:-4]}_preamble",
                    category="SCHOLARSHIPS",
                    school="University Wide",
                    programme="Multiple / General",
                    academic_year="2026-27",
                    source_file=source_file,
                    source_section="Scholarship Policy Overview",
                    source_page=None,
                    content_type="scholarship_overview",
                    original_content=raw_sec.strip(),
                    normalized_content=clean_sec_str,
                    attributes={"section_type": "preamble"}
                )
                records.append(rec)
                continue

            sec_title = first_line.replace("#", "").strip()

            # Now sub-divide section into subsections by '##' or '###'
            sub_raw = re.split(r"\n(?=#{2,3}\s+)", raw_sec)
            sub_clean = re.split(r"\n(?=#{2,3}\s+)", clean_sec)

            for sub_idx, sub_c in enumerate(sub_clean):
                sub_r = sub_raw[sub_idx] if sub_idx < len(sub_raw) else sub_c
                sub_c_str = sub_c.strip()
                if not sub_c_str:
                    continue

                sub_first = sub_c_str.splitlines()[0].replace("#", "").strip()

                # Detect programmes and percentage tiers
                canonical_prog = None
                for prog_key in ["BTech", "BCA", "BSc", "BDes", "BBA", "BCom", "BA-LL.B", "BBA-LL.B", "MBA", "MCA", "MTech", "LLM"]:
                    if prog_key.lower() in sub_c_str.lower():
                        c_prog, _ = self.entity_normalizer.normalize_programme(prog_key)
                        if c_prog:
                            canonical_prog = c_prog
                            break

                sch_cat = "Merit Scholarship"
                if "haryana" in sub_c_str.lower():
                    sch_cat = "Haryana Domicile Fee Concession"
                elif "girl child" in sub_c_str.lower():
                    sch_cat = "Girl Child Concession"
                elif "sibling" in sub_c_str.lower():
                    sch_cat = "Sibling Concession"
                elif "alumn" in sub_c_str.lower():
                    sch_cat = "NCU Alumnus Concession"

                # Extract score ranges and percentage concessions
                percent_matches = re.findall(r"(\d+)%\s*(?:tuition fee\s*)?scholarship", sub_c_str, re.I)
                concessions = [int(p) for p in percent_matches]

                # Precise ranges: 90% to 94.99% or 95% and above
                ranges = []
                for m in re.finditer(r"(?:obtain|between)?\s*(\d+(?:\.\d+)?%)\s*(?:and|to|–|-)\s*(\d+(?:\.\d+)?%)", sub_c_str, re.I):
                    ranges.append(f"{m.group(1)}-{m.group(2)}")
                for m in re.finditer(r"(\d+(?:\.\d+)?%)\s*(?:or above|and above|\+)", sub_c_str, re.I):
                    ranges.append(f">={m.group(1)}")

                rec_id = f"scholarship_{source_file[:-4]}_{sec_idx:02d}_{sub_idx:02d}"
                rec = NormalizedRecord(
                    document_id=rec_id,
                    category="SCHOLARSHIPS",
                    school="University Wide",
                    programme=canonical_prog or "Multiple / General",
                    academic_year="2026-27",
                    source_file=source_file,
                    source_section=f"{sec_title} - {sub_first}",
                    source_page=None,
                    content_type="scholarship_tier",
                    original_content=sub_r.strip(),
                    normalized_content=sub_c_str,
                    attributes={
                        "scholarship_category": sch_cat,
                        "concession_percentages": concessions,
                        "score_ranges": ranges,
                        "applicable_component": "Tuition Fee",
                        "requires_cgpa_retention": "8.5" in sub_c_str or "cgpa" in sub_c_str.lower()
                    }
                )
                records.append(rec)

        return records

    # --------------------------------------------------------------------------
    # 4. ADMISSION POLICIES EXTRACTOR
    # --------------------------------------------------------------------------
    def _extract_admission_policies(
        self, source_file: str, cleaned_text: str, raw_text: str
    ) -> List[NormalizedRecord]:
        records: List[NormalizedRecord] = []
        school_default = self._detect_school_from_filename(source_file)

        # Split by PAGE markers: '--- PAGE X OF Y ---'
        raw_pages = re.split(r"\n(?=---\s*PAGE\s*\d+\s*OF\s*\d+\s*---)", raw_text, flags=re.I)
        clean_pages = re.split(r"\n(?=---\s*PAGE\s*\d+\s*OF\s*\d+\s*---)", cleaned_text, flags=re.I)

        for p_idx, clean_p in enumerate(clean_pages):
            raw_p = raw_pages[p_idx] if p_idx < len(raw_pages) else clean_p
            clean_p_str = clean_p.strip()
            if not clean_p_str:
                continue

            page_num_match = re.search(r"---\s*PAGE\s*(\d+)\s*OF\s*(\d+)\s*---", clean_p_str, re.I)
            page_num = int(page_num_match.group(1)) if page_num_match else (p_idx if p_idx > 0 else 1)

            first_line = clean_p_str.splitlines()[0]
            # Identify section title (usually first heading after page marker)
            headings = [l for l in clean_p_str.splitlines() if l.strip().startswith("#")]
            sec_title = headings[0].replace("#", "").strip() if headings else f"Page {page_num}"

            # Classify content type
            p_lower = clean_p_str.lower()
            if "table 1" in p_lower or "seat intake" in p_lower or "programmes offered" in p_lower:
                content_type = "policy_seat_intake"
            elif "table 2" in p_lower or "merit calculation" in p_lower or "selection criteria" in p_lower:
                content_type = "policy_selection_merit"
            elif "table 3" in p_lower or "fee structure" in p_lower or "tuition fee" in p_lower:
                content_type = "policy_fee_structure"
            elif "table 4" in p_lower or "admission schedule" in p_lower or "calendar" in p_lower:
                content_type = "policy_admission_schedule"
            elif "table 5" in p_lower or "refund" in p_lower or "cancellation" in p_lower:
                content_type = "policy_refund_rules"
            elif "table 6" in p_lower or "general rules" in p_lower or "laptop" in p_lower or "conduct" in p_lower:
                content_type = "policy_general_rules"
            elif "cover" in p_lower or "statutory accreditation" in p_lower:
                content_type = "policy_cover_accreditation"
            elif "disclaimer" in p_lower:
                content_type = "policy_disclaimer"
            else:
                content_type = "policy_clause"

            # Detect programme if page is course-specific
            canonical_prog = None
            for p_name in ["BTech CSE", "BTech ECE", "BTech Robotics & AI", "BBA-LL.B (Hons)", "BA-LL.B (Hons)", "MBA", "BCA", "BBA", "BCom", "MTech", "MCA"]:
                if p_name.lower() in p_lower:
                    cp, _ = self.entity_normalizer.normalize_programme(p_name)
                    if cp:
                        canonical_prog = cp
                        break

            # Check for fee numbers if it's a fee page
            extracted_fees = {}
            if "policy_fee" in content_type or "fee" in p_lower:
                for line in clean_p_str.splitlines():
                    stripped_l = line.strip()
                    if stripped_l.startswith("|") and stripped_l.endswith("|"):
                        cols = [c.strip() for c in stripped_l.split("|")[1:-1]]
                        if len(cols) >= 4 and any(k in cols[0].lower() for k in ["btech", "bba", "mba", "llb", "bca", "mtech", "bdes", "bsc", "master", "bachelor"]):
                            prog_cell = cols[0]
                            # Column 3 is Total Annual Fee for Indian Students (Index 0 is Prog, 1 is Tuition, 2 is Dev, 3 is Total)
                            total_curr = self.text_normalizer.parse_currency(cols[3])
                            if not total_curr and len(cols) > 2:
                                total_curr = self.text_normalizer.parse_currency(cols[2])
                            if total_curr and total_curr["amount"] >= 50000:
                                c_prog, _ = self.entity_normalizer.normalize_programme(prog_cell)
                                fee_key = c_prog or prog_cell
                                extracted_fees[fee_key] = total_curr["amount"]

            rec_id = f"policy_{source_file[:-4]}_p{page_num:02d}"
            rec = NormalizedRecord(
                document_id=rec_id,
                category="ADMISSION_POLICIES",
                school=school_default,
                programme=canonical_prog or "Multiple / General",
                academic_year="2026-27",
                source_file=source_file,
                source_section=sec_title,
                source_page=page_num,
                content_type=content_type,
                original_content=raw_p.strip(),
                normalized_content=clean_p_str,
                entities={
                    "entrance_examinations": self.entity_normalizer.normalize_entrance_exams(clean_p_str)
                },
                attributes={
                    "page_number": page_num,
                    "policy_school": school_default,
                    "extracted_fees": extracted_fees,
                    "has_refund_slabs": "100%" in clean_p_str and "refund" in p_lower
                }
            )
            records.append(rec)

        return records

    def _extract_generic(
        self, category: str, source_file: str, cleaned_text: str, raw_text: str
    ) -> List[NormalizedRecord]:
        rec = NormalizedRecord(
            document_id=f"{category.lower()}_{source_file[:-4]}_001",
            category=category.upper(),
            school="University Wide",
            academic_year="2026-27",
            source_file=source_file,
            source_section="General Document",
            content_type="general",
            original_content=raw_text.strip(),
            normalized_content=cleaned_text.strip()
        )
        return [rec]
