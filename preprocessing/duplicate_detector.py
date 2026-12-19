"""
Duplicate Detector for NCU Admission Assistant RAG Pipeline.
Implements:
1. Exact duplicate detection (SHA-256 hash matching)
2. Normalized text duplicate detection (case/space-insensitive hash)
3. Near-duplicate detection (difflib SequenceMatcher / token overlap >= 0.85)
4. Repeated paragraph detection (cross-programme policy clauses)
5. Cross-document overlap detection
Preserves all records and produces an actionable duplicate report.
"""

import re
import hashlib
from difflib import SequenceMatcher
from typing import Dict, List, Tuple, Any, Optional
from pydantic import BaseModel, Field

from preprocessing.metadata_extractor import NormalizedRecord

class DuplicateCandidate(BaseModel):
    duplicate_type: str  # exact, normalized, near_duplicate, repeated_clause, cross_doc_overlap
    doc_id_1: str
    doc_id_2: str
    source_file_1: str
    source_file_2: str
    category_1: str
    category_2: str
    programme_1: Optional[str]
    programme_2: Optional[str]
    similarity_score: float
    matching_sample: str
    recommended_action: str
    explanation: str

class DuplicateDetector:
    def __init__(self, near_duplicate_threshold: float = 0.85):
        self.threshold = near_duplicate_threshold

    def _normalize_for_comparison(self, text: str) -> str:
        t = text.lower()
        t = re.sub(r"[^\w\s]", "", t)
        t = re.sub(r"\s+", " ", t).strip()
        return t

    def detect_exact_duplicates(self, records: List[NormalizedRecord]) -> List[DuplicateCandidate]:
        """Detects byte-for-byte exact matches."""
        seen: Dict[str, NormalizedRecord] = {}
        duplicates: List[DuplicateCandidate] = []

        for rec in records:
            h = hashlib.sha256(rec.original_content.encode("utf-8")).hexdigest()
            if h in seen:
                prev = seen[h]
                duplicates.append(
                    DuplicateCandidate(
                        duplicate_type="exact",
                        doc_id_1=prev.document_id,
                        doc_id_2=rec.document_id,
                        source_file_1=prev.source_file,
                        source_file_2=rec.source_file,
                        category_1=prev.category,
                        category_2=rec.category,
                        programme_1=prev.programme,
                        programme_2=rec.programme,
                        similarity_score=1.0,
                        matching_sample=rec.original_content[:150],
                        recommended_action="preserve_both_differentiate_metadata" if prev.programme != rec.programme else "review_redundancy",
                        explanation="Exact byte-for-byte matching content found across records."
                    )
                )
            else:
                seen[h] = rec
        return duplicates

    def detect_normalized_duplicates(self, records: List[NormalizedRecord]) -> List[DuplicateCandidate]:
        """Detects matches after whitespace, case, and punctuation normalization."""
        seen: Dict[str, NormalizedRecord] = {}
        duplicates: List[DuplicateCandidate] = []

        for rec in records:
            norm = self._normalize_for_comparison(rec.normalized_content)
            if len(norm) < 50:  # Skip trivial headings
                continue
            h = hashlib.sha256(norm.encode("utf-8")).hexdigest()
            if h in seen:
                prev = seen[h]
                # Avoid re-reporting exact duplicates
                if prev.original_content != rec.original_content:
                    duplicates.append(
                        DuplicateCandidate(
                            duplicate_type="normalized",
                            doc_id_1=prev.document_id,
                            doc_id_2=rec.document_id,
                            source_file_1=prev.source_file,
                            source_file_2=rec.source_file,
                            category_1=prev.category,
                            category_2=rec.category,
                            programme_1=prev.programme,
                            programme_2=rec.programme,
                            similarity_score=0.99,
                            matching_sample=rec.normalized_content[:150],
                            recommended_action="preserve_both_differentiate_metadata" if prev.source_file != rec.source_file else "review_formatting",
                            explanation="Normalized text match: same semantic text under minor formatting variance."
                        )
                    )
            else:
                seen[h] = rec
        return duplicates

    def detect_near_duplicates(self, records: List[NormalizedRecord]) -> List[DuplicateCandidate]:
        """
        Detects near duplicates with similarity >= threshold.
        Compares pairwise within similar lengths and categories.
        """
        duplicates: List[DuplicateCandidate] = []
        n = len(records)

        # To keep performance optimal, group by category or length buckets
        for i in range(n):
            rec_a = records[i]
            norm_a = self._normalize_for_comparison(rec_a.normalized_content)
            len_a = len(norm_a)
            if len_a < 80:
                continue

            # Compare against subsequent records
            for j in range(i + 1, n):
                rec_b = records[j]
                norm_b = self._normalize_for_comparison(rec_b.normalized_content)
                len_b = len(norm_b)
                if len_b < 80:
                    continue

                # Quick length filter: if lengths differ by more than 20%, ratio cannot exceed threshold
                len_diff = abs(len_a - len_b) / max(len_a, len_b)
                if len_diff > (1.0 - self.threshold):
                    continue

                # Fast token overlap filter (Jaccard similarity)
                tokens_a = set(norm_a.split())
                tokens_b = set(norm_b.split())
                intersection = len(tokens_a & tokens_b)
                union = len(tokens_a | tokens_b)
                if union == 0 or (intersection / union) < 0.70:
                    continue

                # SequenceMatcher ratio
                ratio = SequenceMatcher(None, norm_a, norm_b).ratio()
                if ratio >= self.threshold and ratio < 0.99:
                    rec_action = (
                        "shared_institutional_clause"
                        if rec_a.source_file != rec_b.source_file
                        else "review_programme_variation"
                    )
                    duplicates.append(
                        DuplicateCandidate(
                            duplicate_type="near_duplicate",
                            doc_id_1=rec_a.document_id,
                            doc_id_2=rec_b.document_id,
                            source_file_1=rec_a.source_file,
                            source_file_2=rec_b.source_file,
                            category_1=rec_a.category,
                            category_2=rec_b.category,
                            programme_1=rec_a.programme,
                            programme_2=rec_b.programme,
                            similarity_score=round(ratio, 4),
                            matching_sample=rec_b.normalized_content[:150],
                            recommended_action=rec_action,
                            explanation=f"Near-duplicate text with {round(ratio*100, 1)}% textual similarity."
                        )
                    )
        return duplicates

    def detect_repeated_paragraphs(self, records: List[NormalizedRecord]) -> List[Dict[str, Any]]:
        """
        Finds identical paragraphs repeated across multiple records (e.g. refund clauses, caution deposit notes).
        """
        para_map: Dict[str, List[Tuple[str, str, str]]] = {}  # norm_para -> list of (doc_id, source_file, programme)
        
        for rec in records:
            paras = [p.strip() for p in rec.normalized_content.split("\n\n") if len(p.strip()) > 80]
            for p in paras:
                norm_p = self._normalize_for_comparison(p)
                if norm_p not in para_map:
                    para_map[norm_p] = []
                para_map[norm_p].append((rec.document_id, rec.source_file, rec.programme or "Multiple"))

        repeated = []
        for norm_p, occurrences in para_map.items():
            if len(occurrences) > 1:
                # Unique files
                files = list(set(o[1] for o in occurrences))
                repeated.append({
                    "occurrence_count": len(occurrences),
                    "unique_files_count": len(files),
                    "files": files,
                    "sample_text": occurrences[0][0],  # doc_id
                    "preview": norm_p[:140] + "...",
                    "documents": [o[0] for o in occurrences],
                    "recommended_action": "cross_programme_shared_policy_clause"
                })

        return sorted(repeated, key=lambda x: x["occurrence_count"], reverse=True)

    def run_full_duplicate_analysis(self, records: List[NormalizedRecord]) -> Dict[str, Any]:
        """Runs all duplicate detection checks and compiles a comprehensive report."""
        exact = self.detect_exact_duplicates(records)
        normalized = self.detect_normalized_duplicates(records)
        near = self.detect_near_duplicates(records)
        repeated_paras = self.detect_repeated_paragraphs(records)

        candidates = exact + normalized + near

        return {
            "total_candidates": len(candidates),
            "exact_duplicate_count": len(exact),
            "normalized_duplicate_count": len(normalized),
            "near_duplicate_count": len(near),
            "repeated_paragraph_types": len(repeated_paras),
            "candidates": [c.model_dump() for c in candidates],
            "repeated_paragraphs": repeated_paras[:20]  # top 20
        }
