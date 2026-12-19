"""
Text Cleaner for NCU Admission Assistant RAG Pipeline.
Implements:
- Unicode normalization using NFC
- Ligature expansion (ﬀ -> ff, ﬁ -> fi, etc.)
- HTML entity decoding
- Line-break hyphenation repair
- Broken sentence reconstruction
- Layout and whitespace hygiene
- Removal of isolated page numbers while preserving meaningful headings and disclaimers.
"""

import re
import html
import unicodedata
from typing import List, Tuple

LIGATURE_MAP = {
    "ﬀ": "ff",
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "ﬅ": "ft",
    "ﬆ": "st",
}

QUOTE_MAP = {
    "“": '"',
    "”": '"',
    "„": '"',
    "‟": '"',
    "’": "'",
    "‘": "'",
    "‛": "'",
    "`": "'",
}

DASH_MAP = {
    "—": " - ",   # em-dash
    "–": "-",     # en-dash to hyphen (preserve range)
    "―": " - ",
    "‒": "-",
}

class TextCleaner:
    def __init__(self):
        pass

    def normalize_unicode(self, text: str) -> str:
        """Applies Unicode normalization NFC."""
        return unicodedata.normalize("NFC", text)

    def decode_html_entities(self, text: str) -> str:
        """Converts HTML entities to standard text."""
        return html.unescape(text)

    def replace_ligatures(self, text: str) -> str:
        """Expands typographical ligatures like ff, fi, fl."""
        for lig, repl in LIGATURE_MAP.items():
            text = text.replace(lig, repl)
        return text

    def normalize_quotes_and_dashes(self, text: str) -> str:
        """Normalizes curved quotes and typographic dashes."""
        for q, repl in QUOTE_MAP.items():
            text = text.replace(q, repl)
        for d, repl in DASH_MAP.items():
            text = text.replace(d, repl)
        return text

    def repair_hyphenated_breaks(self, text: str) -> str:
        """
        Repairs words broken across lines with a hyphen (e.g. 'appli-\ncable' -> 'applicable').
        Preserves intentional bullet points or list items.
        """
        # Match word ending in hyphen, newline, and word continuation starting with lowercase
        pattern = re.compile(r"([A-Za-z]{2,})-\n\s*([a-z]{2,})")
        return pattern.sub(r"\1\2", text)

    def clean_isolated_page_artifacts(self, lines: List[str]) -> List[str]:
        """
        Removes isolated page numbers (e.g. a line containing just '2' or '3' right after page break).
        Preserves lines that are part of tables or numbered clauses (e.g. '1.', '2.1').
        """
        cleaned_lines = []
        skip_next = False
        for i, line in enumerate(lines):
            stripped = line.strip()
            # If standalone number (1-3 digits) and adjacent to page marker or 'Admission' header
            if stripped.isdigit() and len(stripped) <= 3:
                # Check surrounding context
                prev_line = lines[i - 1].strip() if i > 0 else ""
                next_line = lines[i + 1].strip() if i + 1 < len(lines) else ""
                if "PAGE" in prev_line or "PAGE" in next_line or next_line.lower() in ["admission", "policy", ""]:
                    # Skip isolated page number artifact
                    continue
            cleaned_lines.append(line)
        return cleaned_lines

    def repair_broken_sentences(self, text: str) -> str:
        """
        Detects sentences broken mid-phrase by newline where the next line starts with lowercase,
        excluding bullet lists, tables, and section headers.
        """
        lines = text.splitlines()
        repaired: List[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            
            # Check if this line looks like a continuation candidate
            if (
                i + 1 < len(lines)
                and stripped
                and not stripped.startswith(("#", "|", "-", "*", "•", "»", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9."))
                and not stripped.endswith((".", ":", ";", "?", "!", "|", "---", "==="))
            ):
                next_line = lines[i + 1]
                next_stripped = next_line.strip()
                # If next line starts with a lowercase letter and isn't a table or header
                if (
                    next_stripped
                    and next_stripped[0].islower()
                    and not next_stripped.startswith(("|", "-", "*", "#"))
                ):
                    # Combine line with next line using single space
                    combined = f"{stripped} {next_stripped}"
                    lines[i + 1] = combined
                    i += 1
                    continue
            
            repaired.append(line)
            i += 1

        return "\n".join(repaired)

    def normalize_whitespace_and_blank_lines(self, text: str) -> str:
        """
        Normalizes internal spaces on lines while respecting indentation.
        Collapses 3+ consecutive blank lines into at most 2 blank lines.
        """
        lines = text.splitlines()
        cleaned_lines = []
        for line in lines:
            if line.strip().startswith("|"):
                # Preserve table row internal pipe formatting
                cleaned_lines.append(line.rstrip())
            else:
                # Collapse excessive internal spaces
                leading_spaces = len(line) - len(line.lstrip(" "))
                indent = " " * leading_spaces
                normalized = re.sub(r"[ \t]+", " ", line.strip())
                cleaned_lines.append(f"{indent}{normalized}" if normalized else "")

        # Collapse multiple blank lines to at most 2 blank lines
        text_joined = "\n".join(cleaned_lines)
        text_joined = re.sub(r"\n{3,}", "\n\n", text_joined)
        return text_joined.strip()

    def clean_document(self, raw_text: str) -> Tuple[str, dict]:
        """
        Executes full text cleaning pipeline on raw text.
        Returns cleaned text and statistics dict.
        """
        stats = {
            "original_length": len(raw_text),
            "original_lines": len(raw_text.splitlines()),
            "operations": []
        }

        # 1. Unicode NFC
        text = self.normalize_unicode(raw_text)
        stats["operations"].append("unicode_nfc")

        # 2. Decode HTML
        text = self.decode_html_entities(text)
        stats["operations"].append("html_entities_decoded")

        # 3. Expand ligatures
        text = self.replace_ligatures(text)
        stats["operations"].append("ligatures_expanded")

        # 4. Quotes and dashes
        text = self.normalize_quotes_and_dashes(text)
        stats["operations"].append("quotes_dashes_normalized")

        # 5. Hyphenated word repair
        text = self.repair_hyphenated_breaks(text)
        stats["operations"].append("hyphenated_breaks_repaired")

        # 6. Isolated page numbers
        lines = text.splitlines()
        lines = self.clean_isolated_page_artifacts(lines)
        text = "\n".join(lines)
        stats["operations"].append("isolated_page_numbers_cleaned")

        # 7. Broken sentence reconstruction
        text = self.repair_broken_sentences(text)
        stats["operations"].append("broken_sentences_reconstructed")

        # 8. Whitespace normalization
        text = self.normalize_whitespace_and_blank_lines(text)
        stats["operations"].append("whitespace_normalized")

        stats["cleaned_length"] = len(text)
        stats["cleaned_lines"] = len(text.splitlines())
        return text, stats

