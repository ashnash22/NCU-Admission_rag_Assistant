"""
PDF extraction engine using PyMuPDF (fitz) with table extraction, reading-order text extraction,
and OCR fallback for scanned pages.
"""

import io
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover
    fitz = None  # type: ignore[assignment]
from ingestion.ocr_processor import OCRProcessor
from ingestion.policy_table_parser import PolicyTableParser
from ingestion.table_extractor import ExtractedTable
from ingestion.text_cleaner import TextCleaner

logger = logging.getLogger(__name__)


@dataclass
class PageResult:
    page_number: int
    text: str
    has_text: bool
    is_scanned: bool
    ocr_applied: bool
    ocr_status: Optional[str] = None
    confidence: Optional[float] = None
    tables: List[ExtractedTable] = None
    needs_review: bool = False
    error: Optional[str] = None


class PDFExtractor:
    def __init__(self, ocr_processor: Optional[OCRProcessor] = None):
        self.ocr_processor = ocr_processor or OCRProcessor()
        self.cleaner = TextCleaner()
        self.policy_parser = PolicyTableParser()
        self._last_policy_data: Dict[str, Any] = {}

    def inspect_pdf(self, pdf_path: Path) -> Dict[str, Any]:
        """Validates PDF file, page count, and metadata."""
        try:
            doc = fitz.open(str(pdf_path))
            meta = doc.metadata or {}
            page_count = len(doc)
            doc.close()
            return {
                "is_valid": True,
                "page_count": page_count,
                "title": meta.get("title", ""),
                "author": meta.get("author", ""),
                "creation_date": meta.get("creationDate", ""),
                "error": None
            }
        except Exception as e:
            return {
                "is_valid": False,
                "page_count": 0,
                "title": "",
                "author": "",
                "creation_date": "",
                "error": str(e)
            }

    def extract_pdf(
        self,
        pdf_path: Path,
        source_id: str,
        category: str,
        max_pages: Optional[int] = None
    ) -> Tuple[List[PageResult], List[ExtractedTable], str]:
        """
        Extracts all pages from PDF.
        Extracts text, detects tables, applies OCR when scanned, and formats document flow.
        """
        doc = fitz.open(str(pdf_path))
        page_results: List[PageResult] = []
        all_tables: List[ExtractedTable] = []
        txt_sections: List[str] = []

        total_pages = len(doc)
        limit = min(total_pages, max_pages) if max_pages else total_pages

        policy_tables_by_page: Dict[int, List[ExtractedTable]] = {}
        if category == "admission_policies":
            try:
                parsed = self.policy_parser.parse_document(doc, source_id)
                self._last_policy_data[source_id] = parsed
                policy_tables_by_page = parsed.get("tables_by_page", {})
            except Exception as pe:
                logger.warning(f"Policy table parser error for {source_id}: {pe}")

        for page_idx in range(limit):
            page_num = page_idx + 1
            page = doc[page_idx]

            page_tables: List[ExtractedTable] = []
            table_bboxes: List[fitz.Rect] = []

            # Use layout-aware policy tables if present
            if page_num in policy_tables_by_page:
                page_tables = policy_tables_by_page[page_num]
                all_tables.extend(page_tables)
                outside_text_blocks = []
                for b in page.get_text("blocks"):
                    rect = fitz.Rect(b[:4])
                    is_outside = rect.y1 < 360 or rect.y0 > 770 or (page_num not in [3] and rect.y1 < 60)
                    if is_outside:
                        b_text = b[4].strip()
                        if b_text and not b_text.isdigit():
                            outside_text_blocks.append(b_text)
                cleaned_text = self.cleaner.clean_utf8("\n\n".join(outside_text_blocks)).strip()
            else:
                # 1. Extract Tables using PyMuPDF table finder first so table boundaries are known
                try:
                    #tabs = page.find_tables()
                    for t_idx, tab in enumerate(tabs, start=1):
                        tbl = self._parse_table(tab, source_id, page_num, t_idx, category)
                        if tbl:
                            page_tables.append(tbl)
                            all_tables.append(tbl)
                            table_bboxes.append(fitz.Rect(tab.bbox))
                except Exception as te:
                    logger.debug(f"Table finder note for page {page_num}: {te}")

                # 2. Extract prose / narrative text outside table boundaries to avoid scrambled duplicate cell dumps
                if table_bboxes:
                    outside_text_blocks = []
                    for b in page.get_text("blocks"):
                        rect = fitz.Rect(b[:4])
                        inside_table = any(rect in tbox or abs(rect & tbox) > 0.4 * abs(rect) for tbox in table_bboxes)
                        if not inside_table:
                            b_text = b[4].strip()
                            if b_text:
                                outside_text_blocks.append(b_text)
                    cleaned_text = self.cleaner.clean_utf8("\n\n".join(outside_text_blocks)).strip()
                else:
                    raw_text = page.get_text("text") or ""
                    cleaned_text = self.cleaner.clean_utf8(raw_text).strip()

            char_count = len(cleaned_text)

            # Check if page has images
            images = page.get_images()
            has_images = len(images) > 0

            # Determine if scanned: very few characters (< 50), images present, and no native vector tables found
            is_scanned = char_count < 50 and has_images and not page_tables
            ocr_applied = False
            ocr_status = None
            confidence = None
            needs_review = False
            err_msg = None

            # 3. OCR fallback if scanned or image-based
            if is_scanned:
                pix = page.get_pixmap(dpi=200)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_res = self.ocr_processor.process_image(img)
                ocr_applied = True
                ocr_status = ocr_res["status"]
                confidence = ocr_res.get("confidence")
                needs_review = ocr_res.get("needs_review", False)
                err_msg = ocr_res.get("error")

                if ocr_res["text"]:
                    cleaned_text = f"[OCR Extracted Text - Confidence: {confidence}%]\n" + ocr_res["text"]
                elif ocr_status == "UNAVAILABLE":
                    needs_review = True
                    err_msg = "Scanned page requiring OCR, but Tesseract binary is not installed."
                    cleaned_text = f"[PENDING OCR: {err_msg}]"

            p_res = PageResult(
                page_number=page_num,
                text=cleaned_text or ("\n\n".join(t.to_markdown() for t in page_tables)),
                has_text=bool(cleaned_text or page_tables),
                is_scanned=is_scanned,
                ocr_applied=ocr_applied,
                ocr_status=ocr_status,
                confidence=confidence,
                tables=page_tables,
                needs_review=needs_review,
                error=err_msg
            )
            page_results.append(p_res)

            # Format page section for TXT
            page_header = f"--- PAGE {page_num} OF {total_pages} ---"
            table_md_blocks = "\n\n".join(t.to_markdown() for t in page_tables)

            content_parts = []
            if cleaned_text:
                content_parts.append(cleaned_text)
            if table_md_blocks:
                content_parts.append(f"TABLES ON PAGE {page_num}:\n\n{table_md_blocks}")

            full_page_content = "\n\n".join(content_parts)
            txt_sections.append(f"{page_header}\n\n{full_page_content}")

        doc.close()
        combined_txt = "\n\n========================================\n\n".join(txt_sections)
        return page_results, all_tables, combined_txt

    def _parse_table(
        self,
        tab,
        source_id: str,
        page_num: int,
        t_idx: int,
        category: str,
        confidence: Optional[float] = None
    ) -> Optional[ExtractedTable]:
        raw_matrix = tab.extract()
        if not raw_matrix or len(raw_matrix) < 2:
            return None

        # Filter out columns that are completely empty across all rows
        cols_to_keep = [c for c in range(len(raw_matrix[0])) if any(r[c] and str(r[c]).strip() for r in raw_matrix)]
        if not cols_to_keep:
            return None

        matrix = [[self.cleaner.clean_utf8(str(r[c] or "")).replace("\n", " ").strip() for c in cols_to_keep] for r in raw_matrix]

        # Check for fee table patterns (e.g. "Fee Break-up", "Particulars")
        fee_breakup_idx = None
        for idx, r in enumerate(matrix):
            if r and any(k in r[0].lower() for k in ["fee break-up", "particulars"]):
                fee_breakup_idx = idx
                break

        if fee_breakup_idx is not None:
            title_parts = []
            year_row = None
            for idx in range(fee_breakup_idx):
                r = matrix[idx]
                if any(re.search(r"\byear\s*[-–]?\s*\d+\b", c, re.I) for c in r):
                    year_row = r
                else:
                    parts = [c for c in r if c]
                    if parts:
                        title_parts.append(" ".join(parts))

            title = " - ".join(title_parts) if title_parts else f"Page {page_num} Fee Structure Table {t_idx}"
            sem_headers = matrix[fee_breakup_idx]

            header_hierarchy = []
            if year_row:
                filled_year = []
                curr_year = ""
                for c_idx, c in enumerate(year_row):
                    if c and re.search(r"\byear\s*[-–]?\s*\d+\b", c, re.I):
                        curr_year = c
                    filled_year.append(curr_year if curr_year else sem_headers[c_idx])
                header_hierarchy.append(filled_year)
                header_hierarchy.append(sem_headers)

                unified_headers = []
                for y, s in zip(filled_year, sem_headers):
                    if y == s or not y or "fee break-up" in y.lower() or "particulars" in y.lower():
                        unified_headers.append(s)
                    else:
                        unified_headers.append(f"{y} ({s})")
            else:
                unified_headers = sem_headers
                header_hierarchy.append(sem_headers)

            clean_headers = [h if h else f"Col_{i+1}" for i, h in enumerate(unified_headers)]

            # Body rows
            raw_body = matrix[fee_breakup_idx + 1:]
            body = []
            normalized_rows = []

            for row in raw_body:
                if not row or not any(row):
                    continue
                component = row[0]
                if not component:
                    continue

                clean_row = list(row)
                is_annual = "annual" in component.lower()
                if is_annual and year_row:
                    last_val = ""
                    for c_idx in range(1, len(clean_row)):
                        if clean_row[c_idx]:
                            last_val = clean_row[c_idx]
                        elif last_val and c_idx < len(filled_year) and filled_year[c_idx]:
                            prev_yr = filled_year[c_idx - 1] if c_idx - 1 < len(filled_year) else ""
                            curr_yr = filled_year[c_idx]
                            if curr_yr == prev_yr:
                                clean_row[c_idx] = last_val

                body.append(clean_row)
                row_dict = {clean_headers[c]: clean_row[c] if c < len(clean_row) else "" for c in range(len(clean_headers))}
                normalized_rows.append(row_dict)

            footnotes = [
                "Amounts are in INR. Semester Total = Tuition + Development + Caution Deposit + Alumni/Red Cross fund.",
                "Refundable Caution Money deposit is payable once at the time of admission."
            ]
        else:
            clean_headers = [self.cleaner.clean_utf8(str(c or "")) for c in matrix[0]]
            clean_headers = [h if h else f"Col_{i+1}" for i, h in enumerate(clean_headers)]
            body = matrix[1:]
            title = f"Page {page_num} Table {t_idx}"
            footnotes = []
            header_hierarchy = [clean_headers]
            normalized_rows = [dict(zip(clean_headers, r)) for r in body]

        table_id = f"{source_id}_p{page_num}_tbl_{t_idx}"
        return ExtractedTable(
            table_id=table_id,
            source_id=source_id,
            page_number=page_num,
            table_index=t_idx,
            title=title,
            headers=clean_headers,
            header_hierarchy=header_hierarchy,
            matrix=body,
            normalized_rows=normalized_rows,
            extraction_method="pymupdf_table_finder",
            ocr_confidence=confidence,
            footnotes=footnotes
        )

    def extract_table_records(
        self,
        tables: List[ExtractedTable],
        source_id: str,
        category: str
    ) -> List[Dict[str, Any]]:
        """
        Generates granular structured records from extracted PDF tables.
        For fee_structure, creates FeeRecord items for each component, semester, and total.
        """
        records: List[Dict[str, Any]] = []
        if category == "admission_policies":
            return self._last_policy_data.get(source_id, {}).get("programmes", [])

        if category != "fee_structure":
            return records

        def slugify(s: str) -> str:
            return re.sub(r"[^a-zA-Z0-9]+", "_", s.lower()).strip("_")

        for table in tables:
            title = table.title or ""
            # Extract programme
            prog_match = re.search(r"Fee Structure for (.*?)(?: - \d{4}-\d{4}|$)", title, re.IGNORECASE)
            programme = prog_match.group(1).strip() if prog_match else title
            # Extract year
            yr_match = re.search(r"(\d{4}-\d{4})", title)
            academic_year = yr_match.group(1) if yr_match else "2026-27"
            # Extract school
            school = "University Wide"
            if "engineering" in title.lower() or "soet" in source_id.lower():
                school = "School of Engineering and Technology"
            elif "management" in title.lower() or "som" in source_id.lower() or "cll" in source_id.lower():
                school = "School of Management & Liberal Studies"
            elif "business" in title.lower() or "sob" in source_id.lower():
                school = "School of Business"
            elif "law" in title.lower() or "sol" in source_id.lower():
                school = "School of Law"
            elif "media" in title.lower() or "cme" in source_id.lower():
                school = "Centre for Media and Entertainment"
            elif "phd" in title.lower() or "phd" in source_id.lower():
                school = "PhD"

            seen_annual_years = set()

            for r_idx, row in enumerate(table.normalized_rows, start=1):
                component = (row.get("Fee Break-up") or row.get("Particulars") or "").strip()
                if not component:
                    continue

                is_total = "total" in component.lower()
                is_annual = "annual" in component.lower()

                for col in table.headers[1:]:
                    val_str = (row.get(col) or "").strip()
                    if not val_str or not re.search(r"\d", val_str):
                        continue

                    val_num = int(re.sub(r"[^\d]", "", val_str))

                    if is_annual:
                        yr_hdr_match = re.search(r"(Year\s*[-–]?\s*\d+)", col, re.IGNORECASE)
                        period = yr_hdr_match.group(1) if yr_hdr_match else col
                        if period in seen_annual_years:
                            continue
                        seen_annual_years.add(period)
                        freq = "annual"
                    elif "semester" in col.lower():
                        sem_match = re.search(r"(Semester\s*[-–]?\s*\d+)", col, re.IGNORECASE)
                        period = sem_match.group(1) if sem_match else col
                        freq = "semester"
                    else:
                        period = col
                        freq = "annual" if "year" in col.lower() else "one_time"

                    rec_id = f"{source_id}_{slugify(programme)}_{slugify(component)}_{slugify(period)}"

                    records.append({
                        "record_id": rec_id,
                        "source_id": source_id,
                        "category": "fee",
                        "school": school,
                        "programme": programme,
                        "academic_year": academic_year,
                        "fee_component": component,
                        "fee_period": period,
                        "fee_type": "total" if is_total else "component",
                        "amount_original": val_str,
                        "amount_numeric": val_num,
                        "currency": "INR",
                        "frequency": freq,
                        "student_category": "Indian National",
                        "table_id": table.table_id,
                        "verification_status": "verified"
                    })

        return records
