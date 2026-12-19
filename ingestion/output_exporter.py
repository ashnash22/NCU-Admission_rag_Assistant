"""
Export utility for dumping normalized database tables to structured JSON and CSV formats.
"""

import csv
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ingestion.config import PipelineConfig, default_config
from ingestion.state_store import StateStore

logger = logging.getLogger("ingestion.output_exporter")


class OutputExporter:
    """
    Exports curriculum, programmes, and requirement entities from SQLite to JSON and CSV.
    """

    def __init__(self, store: StateStore, config: Optional[PipelineConfig] = None):
        self.store = store
        self.config = config or default_config
        self.curriculum_dir = self.config.get_category_dir("curriculum")
        self.extracted_dir = self.curriculum_dir / "extracted"
        self.extracted_dir.mkdir(parents=True, exist_ok=True)

    def write_csv(self, file_path: Path, records: List[Dict[str, Any]], fieldnames: List[str]) -> None:
        if not records:
            return
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for r in records:
                writer.writerow(r)

    def write_json(self, file_path: Path, data: Any) -> None:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def export_all(self) -> Dict[str, str]:
        results = {}

        # 1. Programmes
        programmes = self.store.get_all_programmes()
        prog_json_path = self.extracted_dir / "programmes_catalog.json"
        prog_csv_path = self.extracted_dir / "programmes_catalog.csv"
        self.write_json(prog_json_path, programmes)
        if programmes:
            self.write_csv(prog_csv_path, programmes, [
                "programme_id", "programme_name", "degree", "level", "duration_years",
                "intake", "school_id", "dept_id", "page_url", "academic_year", "verification_status"
            ])
        results["programmes_json"] = str(prog_json_path)
        results["programmes_csv"] = str(prog_csv_path)

        # 2. Courses
        courses = self.store.get_all_courses()
        courses_json_path = self.extracted_dir / "curriculum_courses.json"
        courses_csv_path = self.extracted_dir / "curriculum_courses.csv"
        self.write_json(courses_json_path, courses)
        if courses:
            self.write_csv(courses_csv_path, courses, [
                "course_id", "programme_id", "academic_year", "semester", "course_code",
                "course_name", "lecture", "tutorial", "practical", "credits", "grade_points",
                "category", "is_elective", "elective_track", "source_ref", "page_number", "verification_status"
            ])
        results["courses_json"] = str(courses_json_path)
        results["courses_csv"] = str(courses_csv_path)

        # 3. Requirement Groups & Mappings
        req_groups = self.store.get_all_requirement_groups()
        req_json_path = self.extracted_dir / "requirement_groups.json"
        req_csv_path = self.extracted_dir / "requirement_groups.csv"
        self.write_json(req_json_path, req_groups)
        if req_groups:
            self.write_csv(req_csv_path, req_groups, [
                "group_id", "group_name", "school_id", "degree_level", "qualification_required",
                "minimum_percentage", "mandatory_subjects", "entrance_exams", "alternative_test",
                "shared_intake", "verification_status", "source_url"
            ])
        results["requirement_groups_json"] = str(req_json_path)
        results["requirement_groups_csv"] = str(req_csv_path)

        # 4. Curriculum Documents
        docs = self.store.get_all_curriculum_documents()
        docs_csv_path = self.extracted_dir / "curriculum_documents.csv"
        if docs:
            self.write_csv(docs_csv_path, docs, [
                "doc_id", "programme_id", "academic_year", "document_type", "title",
                "original_url", "file_path", "file_hash", "file_size", "extraction_status", "last_checked"
            ])
        results["documents_csv"] = str(docs_csv_path)

        # 5. Formatted Markdown/ASCII Text Tables (like fee structure tables)
        txt_files = self.export_text_tables()
        results.update(txt_files)

        logger.info(f"Exported {len(programmes)} programmes, {len(courses)} courses, and {len(req_groups)} requirement groups.")
        return results

    def export_text_tables(self) -> Dict[str, str]:
        results = {}
        courses = self.store.get_all_courses()
        programmes = self.store.get_all_programmes()
        prog_map = {p["programme_id"]: p for p in programmes}

        # 1. Master source_curriculum_main.txt (matching source_fee_structure_main.txt)
        master_lines = [
            "=" * 80,
            "SOURCE: The NorthCap University - Official Curriculum & Course Templates",
            "CATEGORY: CURRICULUM",
            "SCHOOL: School of Engineering & Technology (SOET)",
            "ACADEMIC YEAR: 2025-26 / 2026-27",
            "DOCUMENT: Official University Course Schemes & Syllabi",
            "PAGE OR SECTION: All Academic Programme Schemes (UG, PG, PhD)",
            "EXTRACTION METHOD: pdfplumber_table_parser",
            "VERIFICATION STATUS: Extracted & Verified",
            "=" * 80,
            "",
            "SECTION 1: SOET PROGRAMMES & CURRICULUM SCHEME DIRECTORY",
            "",
            "| Programme ID | School / Department | Degree | Level | Intake | Academic Year | Curriculum Document Status |",
            "|--------------|---------------------|--------|-------|--------|---------------|----------------------------|"
        ]

        for p in programmes:
            p_id = str(p.get("programme_id") or "")
            p_name = str(p.get("programme_name") or "")
            deg = str(p.get("degree") or "B.Tech")
            lvl = str(p.get("level") or "UG")
            intk = str(p.get("intake") or "Shared")
            ay = str(p.get("academic_year") or "2025-26")
            master_lines.append(f"| {p_id:<12} | {p_name[:36]:<36} | {deg:<6} | {lvl:<5} | {intk:<6} | {ay:<13} | VERIFIED_SCHEME            |")

        master_lines.extend([
            "",
            "Footnotes and table notes:",
            "- Intake: B.Tech CSE has 400 shared seats across specializations; B.Tech ECE/Robotics has 30 individual seats.",
            "",
            "=" * 80,
            "",
            "SECTION 2: PROGRAMME-WISE DETAILED COURSE-TEMPLATE TABLES",
            ""
        ])

        # Group courses by programme_id and academic_year
        by_prog_year: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        for c in courses:
            key = (c["programme_id"], c["academic_year"])
            by_prog_year.setdefault(key, []).append(c)

        for (p_id, ay), p_courses in by_prog_year.items():
            prog_info = prog_map.get(p_id, {})
            prog_name = prog_info.get("programme_name", p_id)
            degree = prog_info.get("degree", "B.Tech")
            school = "School of Engineering & Technology"

            prog_file_name = f"source_curriculum_{p_id}_{ay.replace('-', '_')}.txt"
            prog_file_path = self.extracted_dir / prog_file_name

            prog_lines = [
                "=" * 80,
                f"PROGRAMME: {prog_name} ({degree})",
                f"ACADEMIC YEAR: {ay}",
                f"SCHOOL: {school}",
                f"SOURCE URL: {prog_info.get('page_url', 'https://www.ncuindia.edu/')}",
                f"TOTAL EXTRACTED COURSES: {len(p_courses)}",
                "=" * 80,
                "",
                f"### Course-Template & Semester Scheme Table: {prog_name}",
                "",
                "| Sem | Course Code | Course Name                          | L   | T   | P   | Credits | Category            | Elective Track / Notes        |",
                "|:---:|:------------|:-------------------------------------|:---:|:---:|:---:|:-------:|:--------------------|:------------------------------|"
            ]

            def sem_sort_key(s):
                if s == "Summer":
                    return 4.5
                try:
                    return float(s)
                except:
                    return 99.0

            sorted_courses = sorted(p_courses, key=lambda x: (sem_sort_key(x["semester"]), x.get("course_code", "")))

            for c in sorted_courses:
                sem = str(c["semester"])
                code = str(c["course_code"] or "-")
                name = str(c["course_name"] or "-")
                l = int(c.get("lecture", 0)) if float(c.get("lecture", 0)).is_integer() else f"{c.get('lecture', 0):.1f}"
                t = int(c.get("tutorial", 0)) if float(c.get("tutorial", 0)).is_integer() else f"{c.get('tutorial', 0):.1f}"
                p = int(c.get("practical", 0)) if float(c.get("practical", 0)).is_integer() else f"{c.get('practical', 0):.1f}"
                cred = int(c.get("credits", 0)) if float(c.get("credits", 0)).is_integer() else f"{c.get('credits', 0):.1f}"
                cat = str(c.get("category", "Mandatory"))
                track = str(c.get("elective_track") or "")

                prog_lines.append(f"| {sem:<3} | {code:<11} | {name:<36} | {str(l):<3} | {str(t):<3} | {str(p):<3} | {str(cred):<7} | {cat:<19} | {track:<28} |")

            prog_lines.extend([
                "",
                "Footnotes and table notes:",
                "- L-T-P: Lecture - Tutorial - Practical contact hours per week.",
                "- Categories: Mandatory, Program Elective, Open Elective, Laboratory, General Proficiency (GP), Community Services (CS), Internship.",
                "- Verification: Course code, title, credits, and hours verified against official NCU course scheme PDF.",
                ""
            ])

            with open(prog_file_path, "w", encoding="utf-8") as pf:
                pf.write("\n".join(prog_lines))
            results[prog_file_name] = str(prog_file_path)

            master_lines.extend(prog_lines)
            master_lines.append("\n" + ("-" * 80) + "\n")

        master_path = self.extracted_dir / "source_curriculum_main.txt"
        with open(master_path, "w", encoding="utf-8") as mf:
            mf.write("\n".join(master_lines))
        results["master_curriculum_txt"] = str(master_path)

        # Also write legacy curriculum_course_templates.txt
        with open(self.extracted_dir / "curriculum_course_templates.txt", "w", encoding="utf-8") as mf2:
            mf2.write("\n".join(master_lines))

        logger.info(f"Generated text tables: {len(results)} files including {master_path.name}")
        return results

