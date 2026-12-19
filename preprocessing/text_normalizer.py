"""
Text Normalizer for NCU Admission Assistant RAG Pipeline.
Handles:
- Currency canonicalization (e.g., "INR 1,00,000", "Rs. 100000", "₹ 1,00,000" -> numeric value and "100000 INR")
  while strictly preserving original text.
- Academic year canonicalization (e.g., "2026-27", "2026–2027", "2026-2030" -> canonical "2026-27")
  while strictly preserving original text.
- Percentage score range normalization without altering precision (e.g., "90%–94.99%" preserved).
- Safe canonical value parsing and regex utilities.
"""

import re
from typing import Dict, List, Optional, Tuple, Any

class TextNormalizer:
    def __init__(self):
        # Regex patterns for currency detection
        # Matches INR 1,00,000 | Rs. 100000 | Rs 1,00,000/- | ₹ 1,00,000 | 1,00,000 INR
        self.currency_pattern = re.compile(
            r"(?:(?:INR|Rs\.?|₹)\s*([\d,]+(?:\.\d{1,2})?)(?:\s*/-)?)|(?:([\d,]+(?:\.\d{1,2})?)\s*(?:INR|Rs\.?|₹))",
            re.IGNORECASE
        )
        # Academic year patterns: 2026-27, 2026-2027, 2026–27, 2026 - 2027, 2026-2030
        self.academic_year_pattern = re.compile(
            r"\b(20\d{2})\s*[-–—/]\s*(20\d{2}|\d{2})\b"
        )
        # Percentage patterns: 90%–94.99%, 85% to 89.99%, 95% and above
        self.percentage_range_pattern = re.compile(
            r"(\d+(?:\.\d+)?)\s*%\s*(?:[-–—]|to)\s*(\d+(?:\.\d+)?)\s*%",
            re.IGNORECASE
        )

    def parse_currency(self, raw_str: str) -> Optional[Dict[str, Any]]:
        """
        Parses a currency string into structured components:
        - original_text
        - amount (numeric int/float)
        - currency (canonical 'INR')
        - canonical_display (e.g. '100000 INR')
        """
        if not raw_str:
            return None
        
        match = self.currency_pattern.search(raw_str)
        if not match:
            # Check if raw_str is just a clean number or with commas
            clean_num = re.sub(r"[^\d.]", "", raw_str)
            if clean_num:
                try:
                    val = float(clean_num)
                    amount = int(val) if val.is_integer() else val
                    return {
                        "original_text": raw_str.strip(),
                        "amount": amount,
                        "currency": "INR",
                        "canonical_display": f"{amount} INR"
                    }
                except ValueError:
                    return None
            return None

        amount_str = match.group(1) or match.group(2)
        amount_clean = amount_str.replace(",", "")
        try:
            val = float(amount_clean)
            amount = int(val) if val.is_integer() else val
            return {
                "original_text": match.group(0).strip(),
                "amount": amount,
                "currency": "INR",
                "canonical_display": f"{amount} INR"
            }
        except ValueError:
            return None

    def canonicalize_currency_in_text(self, text: str) -> str:
        """
        Replaces currency notations with canonical '<amount> INR' format.
        Preserves original values in extracted metadata, but cleans text for RAG.
        """
        def _replace_curr(m):
            amt_str = (m.group(1) or m.group(2)).replace(",", "")
            try:
                val = float(amt_str)
                amt = int(val) if val.is_integer() else val
                return f"{amt} INR"
            except ValueError:
                return m.group(0)

        return self.currency_pattern.sub(_replace_curr, text)

    def parse_academic_year(self, raw_str: str) -> Optional[Dict[str, Any]]:
        """
        Normalizes academic year strings:
        - '2026-27' -> '2026-27'
        - '2026–2027' -> '2026-27'
        - '2026-2030' -> '2026-30' (or multi-year span)
        """
        if not raw_str:
            return None

        match = self.academic_year_pattern.search(raw_str)
        if not match:
            return None

        start_year = match.group(1)
        end_str = match.group(2)

        if len(end_str) == 4:
            end_short = end_str[2:]
        else:
            end_short = end_str

        canonical = f"{start_year}-{end_short}"
        return {
            "original_text": match.group(0).strip(),
            "start_year": int(start_year),
            "end_year": int(start_year[:2] + end_short) if len(end_short) == 2 else int(end_str),
            "canonical_year": canonical
        }

    def canonicalize_academic_year_in_text(self, text: str) -> str:
        """
        Normalizes academic years in text to 'YYYY-YY'.
        """
        def _replace_ay(m):
            start = m.group(1)
            end = m.group(2)
            end_short = end[2:] if len(end) == 4 else end
            return f"{start}-{end_short}"

        return self.academic_year_pattern.sub(_replace_ay, text)

    def parse_percentage_range(self, raw_str: str) -> Optional[Dict[str, Any]]:
        """
        Parses percentage range without losing floating precision:
        e.g. '90%–94.99%' -> min_percentage: 90.0, max_percentage: 94.99
        """
        match = self.percentage_range_pattern.search(raw_str)
        if not match:
            # Check for '>= 95%' or '95% and above'
            above_match = re.search(r"(\d+(?:\.\d+)?)\s*%\s*(?:and above|& above|\+)", raw_str, re.IGNORECASE)
            if above_match:
                min_p = float(above_match.group(1))
                return {
                    "original_text": above_match.group(0).strip(),
                    "min_percentage": min_p,
                    "max_percentage": 100.0,
                    "canonical_range": f"{min_p}%-100%"
                }
            return None

        min_val = float(match.group(1))
        max_val = float(match.group(2))
        return {
            "original_text": match.group(0).strip(),
            "min_percentage": min_val,
            "max_percentage": max_val,
            "canonical_range": f"{match.group(1)}%-{match.group(2)}%"
        }

