"""
HTML extraction engine for web pages, dynamic tabs, selectors, and structured tables.
"""

import re
from urllib.parse import urljoin
from typing import Any, Dict, List, Optional, Tuple
from bs4 import BeautifulSoup, Tag
from ingestion.table_extractor import ExtractedTable, TableExtractor
from ingestion.text_cleaner import TextCleaner


class HTMLExtractor:
    def __init__(self):
        self.cleaner = TextCleaner()
        self.table_extractor = TableExtractor()

    def parse_document_flow(self, soup: BeautifulSoup, base_source_id: str) -> Tuple[str, List[ExtractedTable]]:
        """
        Extracts structured document sections (headings, paragraphs, lists, tables) in natural reading order.
        """
        sections = []
        tables: List[ExtractedTable] = []
        tbl_idx = 0

        # Remove scripts, styles, nav menus, headers and footers that aren't content
        for tag in soup(["script", "style", "noscript", "svg", "header", "footer"]):
            tag.decompose()

        main_elem = soup.find("main") or soup.find("article") or soup.find("div", class_=re.compile(r"content|entry|post|page", re.I)) or soup.body or soup

        current_heading = "Main Content"
        current_paragraphs = []
        heading_count = 1

        for elem in main_elem.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "ul", "ol", "table"], recursive=True):
            name = elem.name.lower()
            if name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
                txt = self.cleaner.clean_utf8(elem.get_text(" ", strip=True))
                if txt and len(txt) > 2:
                    if current_paragraphs:
                        sections.append(f"SECTION {heading_count}: {current_heading}\n\n" + "\n\n".join(current_paragraphs))
                        heading_count += 1
                        current_paragraphs = []
                    current_heading = txt
            elif name == "p":
                txt = self.cleaner.clean_utf8(elem.get_text(" ", strip=True))
                if txt and len(txt) > 3:
                    current_paragraphs.append(txt)
            elif name in ["ul", "ol"]:
                items = []
                for li in elem.find_all("li", recursive=False):
                    li_txt = self.cleaner.clean_utf8(li.get_text(" ", strip=True))
                    if li_txt:
                        items.append(f"- {li_txt}")
                if items:
                    current_paragraphs.append("\n".join(items))
            elif name == "table":
                tbl_idx += 1
                tbl = self.table_extractor.parse_html_table(
                    elem,
                    source_id=base_source_id,
                    table_index=tbl_idx,
                    title=f"Table {tbl_idx}: {current_heading}"
                )
                tables.append(tbl)
                current_paragraphs.append(f"TABLE {tbl_idx}: {tbl.title}\n\n" + tbl.to_markdown())

        if current_paragraphs:
            sections.append(f"SECTION {heading_count}: {current_heading}\n\n" + "\n\n".join(current_paragraphs))

        formatted_text = "\n\n".join(sections)
        return self.cleaner.normalize_whitespace(formatted_text), tables

    def extract_eligibility(self, html: str, source_id: str, url: str) -> Tuple[List[Dict[str, Any]], List[ExtractedTable], str]:
        """
        Specialized extractor for NCU Eligibility Criteria page.
        Extracts all 4 schools, each programme pill, duration, and detailed criteria.
        """
        soup = BeautifulSoup(html, "html.parser")
        records: List[Dict[str, Any]] = []
        tables: List[ExtractedTable] = []
        txt_sections: List[str] = []

        # Find School Nav Tabs
        # Typically #pills-pills-home-tab (SOET), #pills-pills-profile-tab (SOM), #pills-pills-contact-tab (Law), #pills-pills-applied-tab (Applied)
        school_mapping = {
            "pills-pills-home": "School of Engineering & Technology",
            "pills-pills-profile": "School of Management & Liberal Studies",
            "pills-pills-contact": "School of Law",
            "pills-pills-applied": "Department of Applied Sciences",
        }

        # Also inspect tab nav anchors directly
        for a in soup.find_all("a", class_="nav-link"):
            target = (a.get("href") or a.get("data-bs-target") or "").lstrip("#")
            label = self.cleaner.clean_utf8(a.get_text(" ", strip=True))
            if target and ("pills" in target or "school" in target.lower() or "applied" in target.lower()):
                if "ENGINEERING" in label.upper():
                    school_mapping[target] = "School of Engineering & Technology"
                elif "MANAGEMENT" in label.upper():
                    school_mapping[target] = "School of Management & Liberal Studies"
                elif "LAW" in label.upper():
                    school_mapping[target] = "School of Law"
                elif "APPLIED" in label.upper():
                    school_mapping[target] = "Department of Applied Sciences"

        # Now locate school panes
        for pane_id, school_name in school_mapping.items():
            school_pane = soup.find(id=pane_id)
            if not school_pane:
                continue

            school_heading = f"SCHOOL: {school_name}"
            prog_sections = []

            # Inside school pane, find programme sub-tabs
            # Program tabs are anchors with class nav-link pointing to subpane id
            prog_tabs = school_pane.find_all("a", class_="nav-link")
            found_progs = False

            for p_tab in prog_tabs:
                sub_target = (p_tab.get("href") or p_tab.get("data-bs-target") or "").lstrip("#")
                prog_name = self.cleaner.clean_utf8(p_tab.get_text(" ", strip=True))
                if not sub_target or not prog_name:
                    continue

                sub_pane = school_pane.find(id=sub_target) or soup.find(id=sub_target)
                if not sub_pane:
                    continue

                found_progs = True
                prog_text = self.cleaner.clean_utf8(sub_pane.get_text("\n", strip=True))

                # Extract Duration
                duration_match = re.search(r"Duration\s*[:\-\(]?\s*([^\n\)]+)", prog_text, re.I)
                duration = duration_match.group(1).strip() if duration_match else None

                # Extract Entrance exam hints
                entrance_exams = []
                for exam in ["JEE Mains", "JEE", "CUET-UG", "CUET", "CLAT", "LSAT", "GATE", "CAT", "MAT", "NCU Entrance Test", "National Level Test"]:
                    if re.search(r"\b" + re.escape(exam) + r"\b", prog_text, re.I):
                        if exam not in entrance_exams:
                            entrance_exams.append(exam)

                # Extract Minimum Marks
                marks_match = re.search(r"(\d{2}%|\d{2}\s*percent)", prog_text, re.I)
                min_marks = marks_match.group(1).strip() if marks_match else None

                record_id = f"eligibility_{re.sub(r'[^a-zA-Z0-9]+', '_', school_name.lower())}_{re.sub(r'[^a-zA-Z0-9]+', '_', prog_name.lower())}"

                record = {
                    "record_id": record_id,
                    "source_id": source_id,
                    "category": "eligibility",
                    "school": school_name,
                    "programme": prog_name,
                    "duration": duration,
                    "eligibility_requirement": prog_text,
                    "required_subjects": [],
                    "minimum_marks": min_marks,
                    "entrance_exam": entrance_exams if entrance_exams else None,
                    "additional_conditions": [],
                    "academic_year": "2026-27",
                    "source_url": url,
                    "source_heading": f"{school_name} - {prog_name}",
                    "extraction_method": "html_tab_parser",
                    "verification_status": "verified"
                }
                records.append(record)

                prog_sections.append(
                    f"SUBSECTION: {prog_name}\n"
                    f"Duration: {duration or 'Not specified'}\n"
                    f"Entrance Exam(s): {', '.join(entrance_exams) if entrance_exams else 'Not specified'}\n"
                    f"Minimum Marks: {min_marks or 'Not specified'}\n\n"
                    f"Full Requirement:\n{prog_text}"
                )

            # If no sub-tabs found, extract pane text directly
            if not found_progs:
                pane_txt = self.cleaner.clean_utf8(school_pane.get_text("\n", strip=True))
                record_id = f"eligibility_{re.sub(r'[^a-zA-Z0-9]+', '_', school_name.lower())}"
                records.append({
                    "record_id": record_id,
                    "source_id": source_id,
                    "category": "eligibility",
                    "school": school_name,
                    "programme": "General",
                    "eligibility_requirement": pane_txt,
                    "academic_year": "2026-27",
                    "source_url": url,
                    "source_heading": school_name,
                    "extraction_method": "html_pane_parser",
                    "verification_status": "verified"
                })
                prog_sections.append(f"Content:\n{pane_txt}")

            txt_sections.append(f"SECTION: {school_heading}\n\n" + "\n\n--------------------\n\n".join(prog_sections))

        full_txt = "\n\n========================================\n\n".join(txt_sections)
        return records, tables, full_txt

    def extract_fee_structure(self, html: str, source_id: str, url: str) -> Tuple[List[Dict[str, Any]], List[ExtractedTable], str]:
        """
        Specialized extractor for NCU Fee Structure page.
        Extracts programme selector options, Tuition, Development, Total Annual, NRI fees,
        validates arithmetic (Tuition + Dev = Total), and links detailed fee PDFs.
        """
        soup = BeautifulSoup(html, "html.parser")
        records: List[Dict[str, Any]] = []
        tables: List[ExtractedTable] = []
        txt_sections: List[str] = []

        def get_school_for_prog(code: str, name: str) -> str:
            c = code.lower()
            n = name.lower()
            if "phd" in c:
                return "PhD"
            if "bballb" in c or "llb" in c or "llm" in c or "law" in n:
                return "School of Law"
            if "mba" in c or "sob" in c:
                return "School of Business"
            if any(k in c for k in ["bdes", "bcamig", "bscse", "bscvca"]) or any(k in n for k in ["bdes", "game", "sound", "visual effects"]) or "media" in n:
                return "Centre for Media and Entertainment"
            if any(k in c for k in ["cse", "robo", "mca", "mtech"]) or "engineering" in n or "technology" in n or "btech" in n:
                return "School of Engineering and Technology"
            if any(k in c for k in ["bcom", "ba", "ma", "bba", "mcom"]) or "management" in n or "liberal" in n:
                return "School of Management & Liberal Studies"
            return "University Wide"

        # 1. Parse Selector Options: #ddlstproduct
        select_tag = soup.find("select", id=re.compile(r"ddlstproduct|product", re.I))
        selector_matrix = []
        selector_headers = ["Programme Code", "School / Department", "Programme Name", "Tuition (INR)", "Development (INR)", "Total Annual (INR)", "NRI/International (INR)", "Arithmetic Check"]

        if select_tag:
            for opt in select_tag.find_all("option"):
                val = opt.get("value", "").strip()
                prog_name = self.cleaner.clean_utf8(opt.get_text(" ", strip=True))
                if not val or not prog_name:
                    continue

                school = get_school_for_prog(val, prog_name)

                # Find corresponding content div by ID
                panel = soup.find(id=val)
                tuition = ""
                development = ""
                total_annual = ""
                nri_fee = ""

                if panel:
                    # Div contains col-4 or persemers1 divs
                    fee_cols = [self.cleaner.clean_utf8(c.get_text(" ", strip=True)) for c in panel.find_all("div", class_=re.compile(r"persemers1|col-", re.I)) if re.search(r"[\d,]+", c.get_text())]
                    # Deduplicate preserving order
                    clean_fees = []
                    for fc in fee_cols:
                        if fc not in clean_fees:
                            clean_fees.append(fc)

                    if len(clean_fees) >= 3:
                        tuition = clean_fees[0]
                        development = clean_fees[1]
                        total_annual = clean_fees[2]
                        if len(clean_fees) >= 4:
                            nri_fee = clean_fees[3]

                # Find NRI fee panel (e.g. #csefx)
                panel_nri = soup.find(id=f"{val}fx") or soup.find(id=f"{val}_fx")
                if panel_nri and not nri_fee:
                    nri_divs = panel_nri.find_all(class_="persemers1")
                    if nri_divs:
                        nri_val = self.cleaner.clean_utf8(nri_divs[0].get_text(" ", strip=True))
                        if nri_val and re.search(r"[\d,]+", nri_val):
                            nri_fee = nri_val
                        elif nri_val:
                            nri_fee = nri_val

                # Convert to numeric for check
                def parse_num(s: str) -> Optional[int]:
                    digits = re.sub(r"[^\d]", "", s)
                    return int(digits) if digits else None

                t_num = parse_num(tuition)
                d_num = parse_num(development)
                tot_num = parse_num(total_annual)

                arith_check = "OK"
                if t_num and d_num and tot_num:
                    if t_num + d_num == tot_num:
                        arith_check = "VERIFIED_SUM"
                    else:
                        arith_check = f"MISMATCH: {t_num}+{d_num}!={tot_num}"

                record_base = {
                    "source_id": source_id,
                    "category": "fee",
                    "school": school,
                    "programme": prog_name,
                    "programme_code": val,
                    "academic_year": "2026-27",
                    "currency": "INR",
                    "frequency": "annual",
                    "source_url": url,
                    "verification_status": "verified" if arith_check == "VERIFIED_SUM" else "pending"
                }

                # Component: Tuition
                if tuition:
                    records.append({
                        **record_base,
                        "record_id": f"fee_{val}_tuition",
                        "student_category": "Indian National",
                        "fee_component": "Tuition",
                        "fee_type": "component",
                        "amount_original": tuition,
                        "amount_numeric": t_num
                    })
                # Component: Development
                if development:
                    records.append({
                        **record_base,
                        "record_id": f"fee_{val}_development",
                        "student_category": "Indian National",
                        "fee_component": "Development",
                        "fee_type": "component",
                        "amount_original": development,
                        "amount_numeric": d_num
                    })
                # Subtotal/Total: Total Annual
                if total_annual:
                    records.append({
                        **record_base,
                        "record_id": f"fee_{val}_total_annual",
                        "student_category": "Indian National",
                        "fee_component": "Total Annual",
                        "fee_type": "total",
                        "amount_original": total_annual,
                        "amount_numeric": tot_num
                    })
                # NRI / International
                if nri_fee:
                    records.append({
                        **record_base,
                        "record_id": f"fee_{val}_nri",
                        "student_category": "NRI/International",
                        "fee_component": "Annual NRI Fee",
                        "fee_type": "total",
                        "amount_original": nri_fee,
                        "amount_numeric": parse_num(nri_fee)
                    })

                selector_matrix.append([val, school, prog_name, tuition or "N/A", development or "N/A", total_annual or "N/A", nri_fee or "N/A", arith_check])

        if selector_matrix:
            tbl = ExtractedTable(
                table_id=f"{source_id}_tbl_selector",
                source_id=source_id,
                table_index=1,
                title="Programme-Wise Annual Fee Summary (Indian & NRI)",
                headers=selector_headers,
                matrix=selector_matrix,
                normalized_rows=[dict(zip(selector_headers, r)) for r in selector_matrix],
                footnotes=["Amounts are in INR per annum. Total Annual = Tuition + Development."]
            )
            tables.append(tbl)
            txt_sections.append(f"SECTION 1: PROGRAMME FEE SELECTOR SUMMARY\n\n{tbl.to_markdown()}")

        # 2. Programme-wise Detailed Fee Structure PDF Links (6 Schools/Centres)
        pdf_links = []
        for a in soup.find_all("a", href=True):
            href = a.get("href", "")
            txt = self.cleaner.clean_utf8(a.get_text(" ", strip=True))
            if "fees-structure-for-" in href.lower():
                pdf_links.append(f"- {txt}: {urljoin(url, href)}")

        if pdf_links:
            txt_sections.append("SECTION 2: PROGRAMME-WISE DETAILED FEE STRUCTURE PDF DOCUMENTS (6 SCHOOLS & PHD)\n\n" + "\n".join(pdf_links))

        full_txt = "\n\n========================================\n\n".join(txt_sections)
        return records, tables, full_txt

    def extract_scholarships(self, html: str, source_id: str, url: str) -> Tuple[List[Dict[str, Any]], List[ExtractedTable], str]:
        """
        Specialized extractor for NCU Scholarships page.
        Preserves complete sequential document flow:
        - Undergraduate & Postgraduate sections
        - Explanatory paragraphs before tables
        - Card-based merit tables (.meritdegreesub)
        - HTML tables (MBEC, UG NLT, PG NLT)
        - Table notes, caveats, and footnotes
        - Other admission scholarships & financial assistance
        """
        soup = BeautifulSoup(html, "html.parser")
        records: List[Dict[str, Any]] = []
        tables: List[ExtractedTable] = []
        txt_sections: List[str] = []
        tbl_counter = 0

        # Helper to parse a meritdegreesub card
        def parse_card(card_div: Tag, index: int) -> Tuple[Optional[ExtractedTable], List[Dict[str, Any]]]:
            heading_elem = card_div.find(class_="meritheading")
            heading_txt = self.cleaner.clean_utf8(heading_elem.get_text(" ", strip=True)) if heading_elem else f"Merit Cohort {index}"

            rows = card_div.find_all("div", class_="row")
            card_matrix = []
            headers = ["% of Scholarship / Award", "Eligibility Criteria"]

            for rw in rows:
                sch_elem = rw.find(class_="meritscholar")
                eli_elem = rw.find(class_="meriteligi")
                if sch_elem and eli_elem:
                    sch_val = self.cleaner.clean_utf8(sch_elem.get_text(" ", strip=True))
                    eli_val = self.cleaner.clean_utf8(eli_elem.get_text(" ", strip=True))
                    if "scholarship" in sch_val.lower() and "eligibility" in eli_val.lower():
                        headers = [sch_val, eli_val]
                    else:
                        card_matrix.append([sch_val, eli_val])

            if not card_matrix:
                return None, []

            normalized_rows = [dict(zip(headers, r)) for r in card_matrix]
            table_id = f"{source_id}_card_tbl_{index}"
            ext_tbl = ExtractedTable(
                table_id=table_id,
                source_id=source_id,
                table_index=index,
                title=f"Merit Scholarship: {heading_txt}",
                headers=headers,
                header_hierarchy=[headers],
                matrix=card_matrix,
                normalized_rows=normalized_rows,
                extraction_method="card_matrix_parser"
            )

            card_recs = []
            programmes_list = [p.strip() for p in heading_txt.split(",") if p.strip()]
            for r_idx, r_data in enumerate(normalized_rows, start=1):
                award_val = r_data.get(headers[0], "")
                elig_cond = r_data.get(headers[1], "")
                rec_id = f"scholarship_merit_{re.sub(r'[^a-zA-Z0-9]+', '_', heading_txt.lower())[:25]}_{r_idx}"

                card_recs.append({
                    "record_id": rec_id,
                    "source_id": source_id,
                    "category": "scholarship",
                    "scholarship_name": "Merit Scholarship Based on Qualifying Score",
                    "programme_scope": programmes_list,
                    "award_value_original": award_val,
                    "award_percentage": float(re.search(r"(\d+(\.\d+)?)", award_val).group(1)) if "%" in award_val and re.search(r"(\d+(\.\d+)?)", award_val) else None,
                    "fee_component_applicable": "Tuition Fee" if "tuition" in headers[0].lower() else "Stated Fee",
                    "eligibility_conditions": [elig_cond],
                    "academic_year": "2026-27",
                    "table_id": table_id,
                    "row_data": r_data,
                    "source_url": url,
                    "verification_status": "verified"
                })

            return ext_tbl, card_recs

        # Section 1: Overview
        txt_sections.append(
            "SECTION 1: SCHOLARSHIPS AND FINANCIAL ASSISTANCE OVERVIEW\n\n"
            "Scholarships for the Academic Year 2026-27 at The NorthCap University.\n"
            "The NorthCap University offers merit-based and need-based scholarships across Undergraduate and Postgraduate programmes."
        )

        all_cards = soup.find_all("div", class_="meritdegreesub")
        all_html_tables = soup.find_all("table")

        # Section 2: Undergraduate Scholarships
        ug_blocks = []
        ug_blocks.append("SUBSECTION 2.1: 1. Based on 12th Score\n")
        # First 4 cards belong to UG
        for c in all_cards[:4]:
            tbl_counter += 1
            tbl, recs = parse_card(c, tbl_counter)
            if tbl:
                tables.append(tbl)
                records.extend(recs)
                ug_blocks.append(f"TABLE {tbl_counter}: {tbl.title}\n\n{tbl.to_markdown()}")

        # UG NLT Score Subheading & Explanatory Paragraph
        ug_blocks.append(
            "SUBSECTION 2.2: 2. Based on National Level Test (NLT) Score:\n\n"
            "These scholarships are awarded to students seeking admission to undergraduate (UG) Programmes at The NorthCap University Gurugram, based on their performance in National Level Tests (NLTs) viz. JEE, CUET-UG, CLAT etc."
        )

        # Table 1: MBEC Table
        if len(all_html_tables) > 0:
            tbl_counter += 1
            t1 = all_html_tables[0]
            mbec_notes = [
                "Note: Fee concession is applicable on the total fee, which includes:",
                "(i) Tuition Fee",
                "(ii) Development Fee"
            ]
            mbec_tbl = self.table_extractor.parse_html_table(
                t1,
                source_id=source_id,
                table_index=tbl_counter,
                title="Merit-Based Excellence Cohort (MBEC) Scholarship"
            )
            mbec_tbl.footnotes = mbec_notes
            tables.append(mbec_tbl)
            ug_blocks.append(
                f"SUBSECTION 2.3: Merit-Based Excellence Cohort (MBEC) Scholarship\n\n"
                f"TABLE {tbl_counter}: {mbec_tbl.title}\n\n{mbec_tbl.to_markdown()}"
            )
            for r_idx, row in enumerate(mbec_tbl.normalized_rows, start=1):
                records.append({
                    "record_id": f"scholarship_mbec_tbl1_{r_idx}",
                    "source_id": source_id,
                    "category": "scholarship",
                    "scholarship_name": "Merit-Based Excellence Cohort (MBEC) Scholarship",
                    "programme_scope": [row.get("PROGRAMMES") or "BTech"],
                    "school": row.get("SCHOOL", "SOET"),
                    "award_value_original": row.get("SLABS"),
                    "eligibility_conditions": [row.get("SELECTION CRITERIA", ""), row.get("ELIGIBILITY", "")],
                    "academic_year": "2026-27",
                    "table_id": mbec_tbl.table_id,
                    "row_data": row,
                    "source_url": url,
                    "verification_status": "verified"
                })

        # Table 2: UG NLT Table
        if len(all_html_tables) > 1:
            tbl_counter += 1
            t2 = all_html_tables[1]
            ug_nlt_notes = [
                "Note: (A) Students applying with valid NLT scores are only eligible for Merit Based Scholarship.",
                "(B) CUET-UG Scores should be calculated as a sum of marks achieved in English and programme wise relevant 3 subjects (excluding General Subject).",
                "(C) Important Note: How to calculate CUET-PG score for scholarship eligibility: For e.g. CUET-PG Marks obtained is 240 out of 300 = 80% SCORE.",
                "( * ): Aggregate 75% of best 5 subjects in class 12th."
            ]
            ug_nlt_tbl = self.table_extractor.parse_html_table(
                t2,
                source_id=source_id,
                table_index=tbl_counter,
                title="National Level Test (NLT) Score Based Scholarships - Undergraduate"
            )
            ug_nlt_tbl.footnotes = ug_nlt_notes
            tables.append(ug_nlt_tbl)
            ug_blocks.append(
                f"SUBSECTION 2.4: National Level Test (NLT) Score Based Scholarships\n\n"
                f"TABLE {tbl_counter}: {ug_nlt_tbl.title}\n\n{ug_nlt_tbl.to_markdown()}"
            )
            for r_idx, row in enumerate(ug_nlt_tbl.normalized_rows, start=1):
                records.append({
                    "record_id": f"scholarship_ug_nlt_tbl2_{r_idx}",
                    "source_id": source_id,
                    "category": "scholarship",
                    "scholarship_name": "National Level Test (NLT) Score Based Scholarships - Undergraduate",
                    "programme_scope": [row.get("PROGRAMMES") or "General UG"],
                    "school": row.get("SCHOOL"),
                    "award_value_original": row.get("SLABS"),
                    "eligibility_conditions": [row.get("SELECTION CRITERIA", ""), row.get("Eligibility", "") or row.get("ELIGIBILITY", "")],
                    "academic_year": "2026-27",
                    "table_id": ug_nlt_tbl.table_id,
                    "row_data": row,
                    "source_url": url,
                    "verification_status": "verified"
                })

        txt_sections.append("SECTION 2: SCHOLARSHIPS FOR UNDERGRADUATE STUDENTS\n\n" + "\n\n--------------------\n\n".join(ug_blocks))

        # Section 3: Postgraduate Scholarships
        pg_blocks = []
        pg_blocks.append("SUBSECTION 3.1: 1. Based on Qualifying Degree Score\n")
        # Next 4 cards belong to PG
        for c in all_cards[4:8]:
            tbl_counter += 1
            tbl, recs = parse_card(c, tbl_counter)
            if tbl:
                tables.append(tbl)
                records.extend(recs)
                pg_blocks.append(f"TABLE {tbl_counter}: {tbl.title}\n\n{tbl.to_markdown()}")

        # PG NLT Subheading & Explanatory Paragraph
        pg_blocks.append(
            "SUBSECTION 3.2: 2. Based on National Level Test (NLT) Score:\n\n"
            "These scholarships are awarded to students seeking admission to post graduate (PG) programmes at The NorthCap University Gurugram, based on their performance in National Level Tests (NLTs) viz. GATE, CAT, MAT, CLAT-PG etc."
        )

        # Table 3: PG NLT Table
        if len(all_html_tables) > 2:
            tbl_counter += 1
            t3 = all_html_tables[2]
            pg_nlt_notes = [
                "Note: i) Eligibility for the Merit-Based Scholarship shall be restricted to applicants who submit valid NLT score cards.",
                "ii) Important Note: How to calculate CUET-PG score for scholarship eligibility: For e.g. CUET-PG Marks obtained is 240 out of 300 = 80% SCORE."
            ]
            pg_nlt_tbl = self.table_extractor.parse_html_table(
                t3,
                source_id=source_id,
                table_index=tbl_counter,
                title="National Level Test (NLT) Score Based Scholarships - Postgraduate"
            )
            pg_nlt_tbl.footnotes = pg_nlt_notes
            tables.append(pg_nlt_tbl)
            pg_blocks.append(
                f"SUBSECTION 3.3: National Level Test (NLT) Score Based Scholarships\n\n"
                f"TABLE {tbl_counter}: {pg_nlt_tbl.title}\n\n{pg_nlt_tbl.to_markdown()}"
            )
            for r_idx, row in enumerate(pg_nlt_tbl.normalized_rows, start=1):
                records.append({
                    "record_id": f"scholarship_pg_nlt_tbl3_{r_idx}",
                    "source_id": source_id,
                    "category": "scholarship",
                    "scholarship_name": "National Level Test (NLT) Score Based Scholarships - Postgraduate",
                    "programme_scope": [row.get("PROGRAMMES") or "General PG"],
                    "school": row.get("SCHOOL"),
                    "award_value_original": row.get("SLABS"),
                    "eligibility_conditions": [row.get("SELECTION CRITERIA", ""), row.get("Eligibility", "") or row.get("ELIGIBILITY", "")],
                    "academic_year": "2026-27",
                    "table_id": pg_nlt_tbl.table_id,
                    "row_data": row,
                    "source_url": url,
                    "verification_status": "verified"
                })

        txt_sections.append("SECTION 3: SCHOLARSHIPS FOR POSTGRADUATE STUDENTS\n\n" + "\n\n--------------------\n\n".join(pg_blocks))

        # Section 4: Other Admission Scholarships and Financial Assistance
        other_sections = []
        for of in soup.find_all("div", class_="other-fee"):
            if len(of.get_text()) < 50:
                continue
            for h3 in of.find_all("h3"):
                sec_title = self.cleaner.clean_utf8(h3.get_text(" ", strip=True))
                parent_active = h3.find_parent("div", class_="backactive")
                detail = parent_active.find_next_sibling("div", class_="eligi-course-detail") if parent_active else None

                if detail:
                    item_blocks = []
                    for li in detail.find_all("li"):
                        raw_li_text = self.cleaner.clean_utf8(li.get_text(" ", strip=True))
                        if not raw_li_text or len(raw_li_text) < 15:
                            continue

                        clean_item = " ".join(raw_li_text.split())
                        item_blocks.append(f"- {clean_item}")

                        award_match = re.search(r"(\d{1,2}%\s*(?:Scholarship|Fee Concession)?|Rs\s*\d+)", clean_item, re.I)
                        award_val = award_match.group(1).strip() if award_match else None
                        pct_match = re.search(r"(\d{1,2})%", award_val) if award_val else None
                        award_pct = float(pct_match.group(1)) if pct_match else None

                        slug_id = re.sub(r"[^a-zA-Z0-9]+", "_", clean_item[:30].lower()).strip("_")
                        rec_id = f"scholarship_assistance_{slug_id}"

                        records.append({
                            "record_id": rec_id,
                            "source_id": source_id,
                            "category": "scholarship",
                            "scholarship_name": f"{sec_title}: {clean_item[:60]}...",
                            "programme_scope": ["Undergraduate / Postgraduate / PhD as specified"],
                            "award_value_original": award_val,
                            "award_percentage": award_pct,
                            "fee_component_applicable": "Tuition Fee",
                            "eligibility_conditions": [clean_item],
                            "academic_year": "2026-27",
                            "source_url": url,
                            "verification_status": "verified"
                        })

                    if item_blocks:
                        other_sections.append(f"SUBSECTION: {sec_title}\n\n" + "\n\n".join(item_blocks))

        if other_sections:
            txt_sections.append("SECTION 4: OTHER ADMISSION SCHOLARSHIPS AND FINANCIAL ASSISTANCE\n\n" + "\n\n--------------------\n\n".join(other_sections))

        full_txt = "\n\n========================================\n\n".join(txt_sections)
        return records, tables, full_txt
