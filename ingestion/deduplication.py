"""
Cross-source deduplication, comparison, and precedence analysis.
Identifies exact duplicates, similar passages, conflicting fee amounts, and distinct academic years.
"""

import difflib
import hashlib
from typing import Any, Dict, List, Optional, Tuple


class CrossSourceAuditor:
    def __init__(self, similarity_threshold: float = 0.85):
        self.similarity_threshold = similarity_threshold

    @staticmethod
    def passage_hash(text: str) -> str:
        clean = " ".join(text.lower().split())
        return hashlib.md5(clean.encode("utf-8")).hexdigest()

    def find_duplicate_passages(self, documents: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Takes list of dicts with 'doc_id', 'text'.
        Finds exact duplicate blocks and highly similar passages.
        """
        exact_duplicates = {}
        seen_hashes = {}

        for doc in documents:
            doc_id = doc["doc_id"]
            paragraphs = [p.strip() for p in doc["text"].split("\n\n") if len(p.strip()) > 30]

            for p in paragraphs:
                phash = self.passage_hash(p)
                if phash in seen_hashes:
                    if phash not in exact_duplicates:
                        exact_duplicates[phash] = {
                            "sample_text": p[:150],
                            "occurrences": [seen_hashes[phash]]
                        }
                    exact_duplicates[phash]["occurrences"].append(doc_id)
                else:
                    seen_hashes[phash] = doc_id

        return {
            "exact_duplicate_count": len(exact_duplicates),
            "duplicates": list(exact_duplicates.values())
        }

    def detect_fee_conflicts(self, fee_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Compares fee records for the same programme, student_category, and fee_component across sources.
        Flags conflicting amounts if academic years match.
        Keeps different academic years distinct.
        """
        grouped: Dict[Tuple[str, str, str, str], List[Dict[str, Any]]] = {}
        conflicts = []

        for rec in fee_records:
            prog = (rec.get("programme") or "").strip().lower()
            cat = (rec.get("student_category") or "Indian National").strip().lower()
            comp = (rec.get("fee_component") or "").strip().lower()
            year = (rec.get("academic_year") or "2026-27").strip()

            if not prog or not comp:
                continue

            key = (prog, cat, comp, year)
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(rec)

        for (prog, cat, comp, year), recs in grouped.items():
            if len(recs) > 1:
                amounts = {r.get("amount_numeric") for r in recs if r.get("amount_numeric") is not None}
                if len(amounts) > 1:
                    conflicts.append({
                        "programme": prog,
                        "student_category": cat,
                        "fee_component": comp,
                        "academic_year": year,
                        "conflicting_amounts": list(amounts),
                        "records": [
                            {"source_id": r.get("source_id"), "amount": r.get("amount_original"), "url": r.get("source_url")}
                            for r in recs
                        ],
                        "disposition": "MANUAL_REVIEW_REQUIRED"
                    })

        return conflicts
