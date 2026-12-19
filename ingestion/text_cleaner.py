"""
Text cleaning and normalization utilities.
Preserves structure, section headings, bullets, and table alignments while cleaning artifacts.
"""

import re
import unicodedata
from typing import List, Optional


class TextCleaner:
    @staticmethod
    def clean_utf8(text: str) -> str:
        if not text:
            return ""
        # Normalize unicode to NFC
        text = unicodedata.normalize("NFC", text)
        # Replace non-breaking spaces and zero-width spaces
        text = text.replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
        # Replace common smart quotes and dashes while preserving meaning
        text = (
            text.replace("\u2018", "'")
            .replace("\u2019", "'")
            .replace("\u201c", '"')
            .replace("\u201d", '"')
            .replace("\u2013", "-")
            .replace("\u2014", " - ")
        )
        return text

    @staticmethod
    def normalize_whitespace(text: str) -> str:
        if not text:
            return ""
        # Strip trailing whitespace on each line, collapse >2 newlines into 2
        lines = [line.rstrip() for line in text.splitlines()]
        cleaned = "\n".join(lines)
        return re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    @staticmethod
    def strip_recurring_headers(lines: List[str], max_header_len: int = 100) -> List[str]:
        """
        Removes repeated running page headers or footers across page boundaries.
        Only removes exact matches that appear with high repetition.
        """
        if not lines:
            return []
        from collections import Counter
        candidate_lines = [l.strip() for l in lines if l.strip() and len(l.strip()) <= max_header_len]
        counts = Counter(candidate_lines)
        # Lines occurring more than 5 times and looking like running header
        repetitive = {k for k, v in counts.items() if v >= 5 and any(term in k.lower() for term in ["northcap", "page", "admission policy"])}
        return [l for l in lines if l.strip() not in repetitive]

    @staticmethod
    def format_heading(title: str, level: int = 1, number: Optional[str] = None) -> str:
        clean_title = TextCleaner.clean_utf8(title).strip()
        prefix = f"SECTION {number}: " if number and level == 1 else (f"SUBSECTION {number}: " if number else "")
        return f"{prefix}{clean_title}"
