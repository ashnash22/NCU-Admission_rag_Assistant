"""
Table extraction and representation engine.
Preserves raw matrices, multi-level/grouped headers, spans, and empty cells.
Generates both faithful Markdown rendering and structured JSON representations.
"""

import json
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from bs4 import BeautifulSoup, Tag


@dataclass
class ExtractedTable:
    table_id: str
    source_id: str
    page_number: Optional[int] = None
    table_index: int = 0
    title: str = ""
    caption: str = ""
    headers: List[str] = field(default_factory=list)
    header_hierarchy: List[List[str]] = field(default_factory=list)
    matrix: List[List[str]] = field(default_factory=list)
    normalized_rows: List[Dict[str, Any]] = field(default_factory=list)
    footnotes: List[str] = field(default_factory=list)
    units_currency: Optional[str] = None
    extraction_method: str = "html_parser"
    ocr_confidence: Optional[float] = None
    validation_status: str = "pending"

    def to_markdown(self) -> str:
        """Renders the matrix to a clean, readable Markdown table."""
        if not self.matrix and not self.headers:
            return ""

        rows_to_render = []
        if self.headers:
            rows_to_render.append(self.headers)
        elif self.header_hierarchy:
            for hrow in self.header_hierarchy:
                rows_to_render.append(hrow)

        rows_to_render.extend(self.matrix)
        if not rows_to_render:
            return ""

        num_cols = max(len(r) for r in rows_to_render)
        # Pad shorter rows
        padded = []
        for r in rows_to_render:
            r_padded = [str(c or "").strip().replace("|", "\\|") for c in r]
            while len(r_padded) < num_cols:
                r_padded.append("")
            padded.append(r_padded)

        # Compute column widths
        widths = [max(len(padded[r][c]) for r in range(len(padded))) for c in range(num_cols)]
        widths = [max(w, 3) for w in widths]

        lines = []
        if self.title:
            lines.append(f"### {self.title}\n")

        # Header line
        header_row = padded[0]
        header_line = "| " + " | ".join(val.ljust(widths[i]) for i, val in enumerate(header_row)) + " |"
        sep_line = "|-" + "-|-".join("-" * widths[i] for i in range(num_cols)) + "-|"
        lines.append(header_line)
        lines.append(sep_line)

        # Remaining rows
        for row in padded[1:]:
            line = "| " + " | ".join(val.ljust(widths[i]) for i, val in enumerate(row)) + " |"
            lines.append(line)

        md = "\n".join(lines)
        if self.footnotes:
            md += "\n\nFootnotes and table notes:\n" + "\n".join(f"- {fn}" for fn in self.footnotes)
        return md

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TableExtractor:
    @staticmethod
    def parse_html_table(
        table_tag: Tag,
        source_id: str,
        table_index: int = 0,
        title: str = "",
        page_number: Optional[int] = None
    ) -> ExtractedTable:
        """
        Parses an HTML table preserving colspan and rowspan using a coordinate grid.
        Guarantees that cells do not shift into incorrect columns.
        """
        caption_elem = table_tag.find("caption")
        caption = caption_elem.get_text(strip=True) if caption_elem else ""

        # Extract footnotes / notes from tfoot or trailing small elements
        footnotes = []
        tfoot = table_tag.find("tfoot")
        if tfoot:
            for tr in tfoot.find_all("tr"):
                fn = tr.get_text(" ", strip=True)
                if fn:
                    footnotes.append(fn)

        all_trs = table_tag.find_all("tr")
        if not all_trs:
            return ExtractedTable(
                table_id=f"{source_id}_tbl_{table_index}",
                source_id=source_id,
                table_index=table_index,
                title=title or caption,
                caption=caption
            )

        # First pass to determine max grid dimensions
        grid: Dict[Tuple[int, int], str] = {}
        row_idx = 0
        header_rows_indices = set()

        for tr in all_trs:
            if tr.parent and tr.parent.name == "tfoot":
                continue
            col_idx = 0
            is_header_row = tr.parent and tr.parent.name == "thead" or bool(tr.find_all("th"))
            if is_header_row:
                header_rows_indices.add(row_idx)

            cells = tr.find_all(["th", "td"], recursive=False)
            for cell in cells:
                # Find next free cell in this row
                while (row_idx, col_idx) in grid:
                    col_idx += 1

                try:
                    rowspan = int(cell.get("rowspan", 1))
                except (ValueError, TypeError):
                    rowspan = 1
                try:
                    colspan = int(cell.get("colspan", 1))
                except (ValueError, TypeError):
                    colspan = 1

                val = " ".join(cell.get_text(" ", strip=True).split())

                for r in range(rowspan):
                    for c in range(colspan):
                        grid[(row_idx + r, col_idx + c)] = val

                col_idx += colspan
            row_idx += 1

        total_rows = row_idx
        total_cols = max((c for r, c in grid.keys()), default=-1) + 1

        if total_rows == 0 or total_cols == 0:
            return ExtractedTable(
                table_id=f"{source_id}_tbl_{table_index}",
                source_id=source_id,
                table_index=table_index,
                title=title or caption,
                caption=caption
            )

        matrix: List[List[str]] = []
        for r in range(total_rows):
            row_data = [grid.get((r, c), "") for c in range(total_cols)]
            matrix.append(row_data)

        # Distinguish headers and body rows
        header_hierarchy = []
        body_matrix = []

        if header_rows_indices:
            max_hdr_idx = max(header_rows_indices)
            # If header rows are at the top, group them
            if max_hdr_idx < total_rows:
                header_hierarchy = matrix[:max_hdr_idx + 1]
                body_matrix = matrix[max_hdr_idx + 1:]
            else:
                body_matrix = matrix
        else:
            # First row as header by default if > 1 row
            if len(matrix) > 1:
                header_hierarchy = [matrix[0]]
                body_matrix = matrix[1:]
            else:
                body_matrix = matrix

        # Flatten multi-level header hierarchy to unified column headers
        unified_headers: List[str] = []
        if header_hierarchy:
            for c in range(total_cols):
                col_parts = []
                for hrow in header_hierarchy:
                    val = hrow[c].strip() if c < len(hrow) else ""
                    if val and val not in col_parts:
                        col_parts.append(val)
                unified_headers.append(" > ".join(col_parts) if col_parts else f"Col_{c+1}")
        else:
            unified_headers = [f"Col_{c+1}" for c in range(total_cols)]

        # Build normalized row dicts
        normalized_rows = []
        for row in body_matrix:
            row_dict = {}
            for c, val in enumerate(row):
                h = unified_headers[c] if c < len(unified_headers) else f"Col_{c+1}"
                row_dict[h] = val
            normalized_rows.append(row_dict)

        return ExtractedTable(
            table_id=f"{source_id}_tbl_{table_index}",
            source_id=source_id,
            page_number=page_number,
            table_index=table_index,
            title=title or caption,
            caption=caption,
            headers=unified_headers,
            header_hierarchy=header_hierarchy,
            matrix=body_matrix,
            normalized_rows=normalized_rows,
            footnotes=footnotes,
            extraction_method="html_parser"
        )

    @staticmethod
    def merge_continuation_tables(base_table: ExtractedTable, cont_table: ExtractedTable) -> ExtractedTable:
        """
        Merges a continuation table from subsequent page into the base table,
        preserving logical table identity, combining matrices, and deduplicating repeated headers.
        """
        merged_matrix = list(base_table.matrix)
        cont_matrix = list(cont_table.matrix)

        # If continuation table starts with repeated headers, skip the header row
        if cont_matrix and cont_matrix[0] == base_table.headers:
            cont_matrix = cont_matrix[1:]
        elif cont_table.headers == base_table.headers:
            # Body rows can be directly appended
            pass

        merged_matrix.extend(cont_matrix)

        merged_normalized = list(base_table.normalized_rows)
        for row in cont_matrix:
            row_dict = {}
            for c, val in enumerate(row):
                h = base_table.headers[c] if c < len(base_table.headers) else f"Col_{c+1}"
                row_dict[h] = val
            merged_normalized.append(row_dict)

        merged_footnotes = list(base_table.footnotes)
        for fn in cont_table.footnotes:
            if fn not in merged_footnotes:
                merged_footnotes.append(fn)

        return ExtractedTable(
            table_id=base_table.table_id,
            source_id=base_table.source_id,
            page_number=base_table.page_number,
            table_index=base_table.table_index,
            title=base_table.title,
            caption=base_table.caption,
            headers=base_table.headers,
            header_hierarchy=base_table.header_hierarchy,
            matrix=merged_matrix,
            normalized_rows=merged_normalized,
            footnotes=merged_footnotes,
            units_currency=base_table.units_currency or cont_table.units_currency,
            extraction_method=base_table.extraction_method,
            validation_status="merged_continuation"
        )
