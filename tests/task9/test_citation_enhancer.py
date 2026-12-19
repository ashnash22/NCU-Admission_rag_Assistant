"""
test_citation_enhancer.py — Automated Unit Tests for Phase 7 Citation Precision & Source Traceability.
"""

import pytest
from scripts.task9.citation_enhancer import CitationEnhancer
from scripts.task5.response_schema import Citation, ConflictWarning


class TestCitationEnhancer:

    @pytest.fixture
    def enhancer(self):
        return CitationEnhancer()

    def test_filter_and_map_citations(self, enhancer):
        citations = [
            Citation(source_file="source_soet.txt", chunk_id="c1", source_section="1.1", snippet="BTech CSE fee is INR 3,27,500"),
            Citation(source_file="source_som.txt", chunk_id="c2", source_section="2.1", snippet="MBA fee is INR 4,64,000"),
        ]
        chunks = [
            {"chunk_id": "c1", "text": "BTech CSE annual fee is INR 3,27,500"},
            {"chunk_id": "c2", "text": "MBA annual fee is INR 4,64,000"},
        ]
        # Answer only mentions BTech CSE fee
        answer = "The annual tuition fee for BTech CSE is INR 3,27,500 as per official schedule."
        
        active_cits, metrics = enhancer.filter_and_map_citations(
            answer_text=answer,
            retrieved_citations=citations,
            retrieved_chunks=chunks,
        )
        assert len(active_cits) >= 1
        assert active_cits[0].chunk_id == "c1"

    def test_format_traceability_footer(self, enhancer):
        citations = [
            Citation(source_file="source_soet.txt", chunk_id="c1", source_section="Table 15.1", source_page=15, academic_year="2026-27")
        ]
        conflicts = [
            ConflictWarning(
                field_name="annual_fee",
                programme="BTech CSE",
                explanation="Official records differ",
                conflicting_entries=[
                    {"annual_fee_inr": 295000, "source": "source_soet.txt", "section": "Table 15.1"}
                ],
            )
        ]
        footer = enhancer.format_traceability_footer("Answer text.", citations, conflicts)
        assert "Verified Official Sources:" in footer
        assert "source_soet.txt" in footer
        assert "Page 15" in footer
        assert "Official Cross-Source Conflict Warning:" in footer
        assert "295,000" in footer
