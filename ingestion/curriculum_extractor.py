"""
Curriculum and Course-Template Table Extractor for NCU Academic Schemes.
Uses pdfplumber and PyMuPDF to extract semester course structures,
L-T-P breakdown, credits, and elective tracks without flattening complex tables.
"""

import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover
    fitz = None  # type: ignore[assignment]

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None  # type: ignore[assignment]

from ingestion.ocr_processor import OCRProcessor
from ingestion.state_store import StateStore

logger = logging.getLogger("ingestion.curriculum_extractor")


class CurriculumExtractor:
    """
    Parses curriculum scheme PDFs and extracts semester-wise course-template tables,
    preserving merged cells, row relationships, L-T-P structures, and elective tracks.
    """

    def __init__(self, store: StateStore, ocr_processor: Optional[OCRProcessor] = None):
        self.store = store
        self.ocr = ocr_processor or OCRProcessor()

    def clean_cell_text(self, cell: Optional[str]) -> str:
        if not cell:
            return ""
        return re.sub(r"\s+", " ", cell).strip()

    def parse_course_cell(self, cell_text: str, current_semester: str) -> Optional[Dict[str, Any]]:
        """
        Parses an individual course entry from a table cell:
        e.g. 'MAL151 Engg. Maths-I (3-0-2)4'
             'CSL106N FOCP-I (2-1-4)5'
             'CSR118 GP 1 Credit'
             'CSS101 CS-I'
             'Program Elective - I (2-0-4)4'
             'Open Elective – 1 (3-0-0)3'
             'CST201 Industrial Training/internship 2'
        """
        text = self.clean_cell_text(cell_text)
        if not text or text in ["1", "2", "3", "4", "5", "6", "7", "8", "Total", "L", "T", "P"]:
            return None

        # Ignore pure column header labels
        low = text.lower()
        if low in ["community services", "hrs. per week", "credits", "gp", "hrs.", "community", "sem", "tracks"]:
            return None
        if "semester course code" in low or "course code, course name" in low:
            return None

        # Ignore credit calculation formulas e.g. '18+1 =19', '21+3 =24', '=19', or pure numbers
        if re.search(r"\d+\s*\+\s*\d+.*=", text) or re.search(r"=\s*\d+$", text) or re.search(r"^\d+\s*=\s*\d+$", text):
            return None
        if re.match(r"^\d+$", text) and len(text) <= 3:
            return None

        lecture = 0.0
        tutorial = 0.0
        practical = 0.0
        credits = 0.0
        grade_points = None

        # 1. Match (L-T-P)Credits pattern like (3-0-2)4 or (2-1-4) 5 or (3-0- 2) 4
        ltp_match = re.search(r"\(\s*(\d+)\s*[-–]\s*(\d+)\s*[-–]\s*(\d+)\s*\)\s*(\d+)?", text)
        if ltp_match:
            lecture = float(ltp_match.group(1))
            tutorial = float(ltp_match.group(2))
            practical = float(ltp_match.group(3))
            if ltp_match.group(4):
                credits = float(ltp_match.group(4))
            raw_prefix = text[:ltp_match.start()].strip()
        else:
            # Check for trailing credits e.g. '4 Credits' or '1 Credit' or '2'
            cred_match = re.search(r"(\d+)\s*(?:credits?|credit)?$", text, re.I)
            if cred_match and len(text) > len(cred_match.group(0)):
                credits = float(cred_match.group(1))
                raw_prefix = text[:cred_match.start()].strip()
            else:
                raw_prefix = text

        # 2. Extract Course Code
        code_match = re.search(r"^([A-Z]{2,4}\s*[-]?\s*\d{3}[A-Z]?)", raw_prefix)
        if code_match:
            course_code = code_match.group(1).replace(" ", "").replace("-", "")
            course_name = raw_prefix[code_match.end():].strip(" -:/")
        else:
            course_code = ""
            course_name = raw_prefix.strip()

        # 3. Categorize course
        is_elective = 0
        if "program elective" in low or re.search(r"\bpe\s*[-–]?\s*\d+", low):
            category = "Program Elective"
            is_elective = 1
        elif "open elective" in low or re.search(r"\boe\s*[-–]?\s*\d+", low):
            category = "Open Elective"
            is_elective = 1
        elif "liberal arts" in low:
            category = "Liberal Arts Elective"
            is_elective = 1
        elif "gp" in low or "proficiency" in low:
            category = "General Proficiency"
            grade_points = 1.0
            if credits == 0.0:
                credits = 1.0
        elif "community" in low or "cs-" in low or "css" in low:
            category = "Community Services"
            if "2 credits" in low:
                credits = 2.0
            elif "1 credit" in low:
                credits = 1.0
        elif "internship" in low or "industrial training" in low:
            category = "Internship"
        elif "project" in low or "seminar" in low:
            category = "Project"
        elif practical > 0 and lecture == 0:
            category = "Laboratory"
        else:
            category = "Mandatory"

        # If no course code, strictly ensure it is a recognized standard curriculum placeholder
        if not course_code:
            valid_placeholders = [
                "program elective", "open elective", "liberal arts",
                "foreign language", "project", "seminar", "engg. maths",
                "industrial training", "internship", "community service",
                "general proficiency", "gp", "cs-", "skill dev", "evs"
            ]
            if not any(v in low for v in valid_placeholders):
                return None

        # Sanity check: don't produce course if course_code is empty and name is too short
        if not course_code and len(course_name) < 4:
            return None

        # Filter out form field labels or syllabus header metadata
        form_keywords = [
            "department:", "course name:", "course code", "prerequisite",
            "objective", "outcome", "evaluation scheme", "text books",
            "reference books", "syllabus", "hrs per week", "hrs."
        ]
        if any(kw in low for kw in form_keywords):
            return None
        if re.match(r"^\d+\.\s+", text):
            return None

        # Default credit calculation if missing
        if credits == 0.0:
            if lecture + tutorial + practical > 0:
                credits = lecture + tutorial + (practical / 2.0)

        # If still no course code and zero credits/hours (and not a recognized requirement like CS/internship), skip
        if not course_code and credits == 0.0 and (lecture + tutorial + practical == 0.0):
            if category not in ["Community Services", "General Proficiency", "Internship"]:
                return None

        return {
            "course_code": course_code or f"NCU-{self.slugify(course_name[:15]).upper()}",
            "course_name": course_name or text,
            "lecture": lecture,
            "tutorial": tutorial,
            "practical": practical,
            "credits": credits,
            "grade_points": grade_points,
            "category": category,
            "is_elective": is_elective,
            "raw_text": text
        }

    def slugify(self, text: str) -> str:
        return re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")

    def _extract_tables_with_fitz(self, pdf_path: Path) -> List[Tuple[int, List[List[List[str]]]]]:
        """
        PyMuPDF (fitz) fallback extractor that reconstructs table structures
        for semester scheme tables and elective track tables.
        """
        if fitz is None:
            logger.warning("fitz (PyMuPDF) is not installed; cannot extract tables via fitz fallback.")
            return []

        doc = fitz.open(str(pdf_path))
        pages_data: List[Tuple[int, List[List[List[str]]]]] = []

        for page_idx, page in enumerate(doc):
            page_num = page_idx + 1
            words = page.get_text("words")
            if not words:
                pages_data.append((page_num, []))
                continue

            low = page.get_text().lower()
            if "program electives for each track" in low or ("tracks" in low and ("pe 1" in low or "pe1" in low)):
                blocks = page.get_text("blocks")
                track_name = "Specialization Track"
                for b in blocks:
                    t = b[4].strip()
                    m_track = re.search(r"Tracks\s+([^\n\r]+)", t, re.I)
                    if m_track:
                        track_name = m_track.group(1).strip()
                        break

                pe_rows: List[List[str]] = [["Tracks", track_name]]
                for b in sorted(blocks, key=lambda b: b[1]):
                    text = b[4].strip()
                    m = re.search(r"^(PE\s*\d+)\s+(.+)$", text, re.M | re.S)
                    if m:
                        pe_label = m.group(1).replace("\n", " ").strip()
                        crs_text = m.group(2).replace("\n", " ").strip()
                        pe_rows.append([pe_label, crs_text])
                pages_data.append((page_num, [pe_rows]))
                continue

            sem_markers: List[Tuple[str, float, float]] = []
            for w in words:
                text = w[4]
                x0, y0, x1, y1 = w[:4]
                if x0 < 70 and y0 > 80:
                    if re.match(r"^[1-8]$", text) or text.lower() == "summer":
                        sem_markers.append((text, y0, y1))
            sem_markers.sort(key=lambda m: m[1])

            sem_table: List[List[str]] = []
            for i, m in enumerate(sem_markers):
                sem_name = m[0]
                y_start = m[1] - 15
                y_end = sem_markers[i + 1][1] - 15 if i + 1 < len(sem_markers) else 650.0

                row_words = [w for w in words if y_start <= w[1] < y_end and w[0] > 70]
                cells: List[str] = [sem_name]
                curr_cell_words: List[Any] = []
                last_x1: Optional[float] = None

                for w in sorted(row_words, key=lambda w: w[0]):
                    x0, y0, x1, y1, text = w[:5]
                    if last_x1 is not None and (x0 - last_x1 > 10):
                        if curr_cell_words:
                            curr_cell_words.sort(key=lambda w: (round(w[1] / 5), w[0]))
                            cells.append(" ".join(cw[4] for cw in curr_cell_words))
                            curr_cell_words = []
                    curr_cell_words.append(w)
                    if last_x1 is None or x1 > last_x1:
                        last_x1 = x1
                if curr_cell_words:
                    curr_cell_words.sort(key=lambda w: (round(w[1] / 5), w[0]))
                    cells.append(" ".join(cw[4] for cw in curr_cell_words))

                sem_table.append(cells)

            pages_data.append((page_num, [sem_table]))

        return pages_data

    def extract_from_pdf(self, pdf_path: Path, doc_record: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Parses curriculum PDF and extracts semester templates and course lists.
        Returns: (course_templates, courses)
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            logger.error(f"PDF file does not exist: {pdf_path}")
            return [], []

        prog_id = doc_record["programme_id"]
        doc_id = doc_record["doc_id"]
        ay = doc_record.get("academic_year", "2025-2026")

        all_templates: List[Dict[str, Any]] = []
        all_courses: List[Dict[str, Any]] = []

        try:
            pages_tables: List[Tuple[int, List[List[List[str]]]]] = []

            # 1. Try pdfplumber if available
            if pdfplumber is not None:
                try:
                    with pdfplumber.open(str(pdf_path)) as pdf:
                        logger.info(f"Extracting tables from {pdf_path.name} via pdfplumber ({len(pdf.pages)} pages)...")
                        for page_idx, page in enumerate(pdf.pages):
                            tables = page.extract_tables() or []
                            pages_tables.append((page_idx + 1, tables))
                except Exception as pe_err:
                    logger.warning(f"pdfplumber extraction failed for {pdf_path.name}: {pe_err}. Falling back to PyMuPDF...")
                    pages_tables = []

            # 2. PyMuPDF fallback if pdfplumber unavailable or returned no tables
            if not pages_tables and fitz is not None:
                logger.info(f"Extracting tables from {pdf_path.name} via PyMuPDF fallback...")
                pages_tables = self._extract_tables_with_fitz(pdf_path)

            current_sem = "1"
            sem_totals: Dict[str, Dict[str, float]] = {}

            for page_num, tables in pages_tables:
                if not tables:
                    logger.info(f"No tables extracted on page {page_num}")
                    continue

                for table_idx, table in enumerate(tables):
                        if not table or len(table) < 2:
                            continue

                        # Check if this table is Programme Elective tracks (e.g. Page 2)
                        is_pe_table = False
                        track_name = ""
                        first_row_text = " ".join([self.clean_cell_text(c) for c in table[0] if c]).lower()
                        if "track" in first_row_text or "programme elective" in first_row_text or "pe 1" in first_row_text or "pe1" in first_row_text:
                            is_pe_table = True
                            if len(table[0]) >= 2 and table[0][1]:
                                track_name = self.clean_cell_text(table[0][1])

                        if is_pe_table:
                            # Process Elective Track Table
                            for r_idx, row in enumerate(table):
                                clean_cells = [self.clean_cell_text(c) for c in row if c and self.clean_cell_text(c)]
                                if not clean_cells:
                                    continue

                                pe_label = clean_cells[0]
                                pe_match = re.search(r"PE\s*(\d+)", pe_label, re.I)
                                if not pe_match:
                                    continue

                                pe_num = pe_match.group(1)
                                sem_approx = str(int(pe_num) + 2) if int(pe_num) <= 6 else "7"

                                for cell in clean_cells[1:]:
                                    parsed = self.parse_course_cell(cell, sem_approx)
                                    if parsed:
                                        parsed["category"] = "Program Elective"
                                        parsed["is_elective"] = 1
                                        parsed["elective_track"] = track_name or doc_record.get("title", "Specialization Track")
                                        parsed["semester"] = sem_approx
                                        parsed["page_number"] = page_num
                                        parsed["template_id"] = f"tpl_{prog_id}_{ay}_sem{sem_approx}"
                                        parsed["course_id"] = f"crs_{prog_id}_{ay}_{parsed['course_code']}_{self.slugify(pe_label)}"
                                        parsed["programme_id"] = prog_id
                                        parsed["academic_year"] = ay
                                        parsed["source_ref"] = f"{pdf_path.name}:P{page_num}:T{table_idx+1}"
                                        all_courses.append(parsed)
                            continue

                        # Process Main Semester Table (Page 1)
                        for r_idx, row in enumerate(table):
                            clean_cells = [self.clean_cell_text(c) for c in row if c and self.clean_cell_text(c)]
                            if not clean_cells:
                                continue

                            # Detect semester indicator from current row or lookahead in next row (Annexure-II layout)
                            row_sem = None
                            first_cell = clean_cells[0]
                            if "total" in first_cell.lower():
                                continue
                            if "summer" in first_cell.lower():
                                row_sem = "Summer"
                            elif re.match(r"^[1-8]$", first_cell):
                                row_sem = first_cell

                            # Lookahead: check if next row has semester number cell (sub-row in merged cell)
                            if not row_sem and r_idx + 1 < len(table):
                                next_clean = [self.clean_cell_text(c) for c in table[r_idx + 1] if c and self.clean_cell_text(c)]
                                if next_clean and re.match(r"^[1-8]$", next_clean[0]):
                                    row_sem = next_clean[0]

                            if row_sem:
                                current_sem = row_sem

                            # Parse course entries in row
                            for c in clean_cells:
                                parsed = self.parse_course_cell(c, current_sem)
                                if parsed:
                                    parsed["semester"] = current_sem
                                    parsed["page_number"] = page_num
                                    parsed["template_id"] = f"tpl_{prog_id}_{ay}_sem{current_sem}"
                                    parsed["course_id"] = f"crs_{prog_id}_{ay}_{current_sem}_{parsed['course_code']}"
                                    parsed["programme_id"] = prog_id
                                    parsed["academic_year"] = ay
                                    parsed["source_ref"] = f"{pdf_path.name}:P{page_num}:T{table_idx+1}:R{r_idx+1}"

                                    # Deduplicate courses within same semester
                                    if not any(c["course_id"] == parsed["course_id"] for c in all_courses):
                                        all_courses.append(parsed)

                # Build templates by semester
                by_sem: Dict[str, List[Dict[str, Any]]] = {}
                for c in all_courses:
                    s = c["semester"]
                    by_sem.setdefault(s, []).append(c)

                for sem, courses in by_sem.items():
                    tot_credits = sum(c.get("credits", 0.0) for c in courses)
                    tot_lec = sum(c.get("lecture", 0.0) for c in courses)
                    tot_tut = sum(c.get("tutorial", 0.0) for c in courses)
                    tot_prac = sum(c.get("practical", 0.0) for c in courses)

                    tpl = {
                        "template_id": f"tpl_{prog_id}_{ay}_sem{sem}",
                        "doc_id": doc_id,
                        "programme_id": prog_id,
                        "academic_year": ay,
                        "semester": sem,
                        "track_name": doc_record.get("title"),
                        "total_credits": tot_credits,
                        "total_lecture": tot_lec,
                        "total_tutorial": tot_tut,
                        "total_practical": tot_prac
                    }
                    all_templates.append(tpl)
                    self.store.upsert_course_template(tpl)

                # Save courses into database
                for crs in all_courses:
                    self.store.upsert_course(crs)

                logger.info(f"Successfully extracted {len(all_templates)} semester templates and {len(all_courses)} courses from {pdf_path.name}")
                return all_templates, all_courses

        except Exception as e:
            logger.error(f"Error parsing PDF {pdf_path}: {e}", exc_info=True)
            return [], []
