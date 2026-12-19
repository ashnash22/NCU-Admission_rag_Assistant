"""
test_citations.py — Automated Unit Tests for Category C: Source Citation & Traceability.

Tests:
- Valid citations correctly matching retrieved evidence
- Detection and rejection of hallucinated chunk IDs
- Detection and rejection of fabricated source file names
- Metadata preservation (page, section, chunk_id, academic_year)
- Traceability across multiple sources
"""

import pytest
from scripts.task5.response_schema import Citation
from scripts.task5.citation_validator import CitationValidator


class TestCitationValidation:

    @pytest.fixture
    def validator(self):
        return CitationValidator()

    @pytest.fixture
    def valid_citations(self):
        return [
            Citation(
                source_file="source_policy_soet.txt",
                chunk_id="chunk_soet_001",
                source_section="Table 15.1",
                source_page=3,
                academic_year="2026-27",
                programme="BTech CSE",
                snippet="BTech CSE annual fee is INR 2,95,000",
            ),
            Citation(
                source_file="source_fee_structure_main.txt",
                chunk_id="chunk_fee_002",
                source_section="Fee Schedule",
                source_page=1,
                academic_year="2026-27",
                programme="BTech CSE",
                snippet="BTech CSE total annual fee INR 3,27,500",
            ),
        ]

    def test_valid_citation_pass(self, validator, valid_citations):
        answer = "BTech CSE annual fee is ₹2,95,000 [chunk_soet_001] or ₹3,27,500 [chunk_fee_002]."
        is_valid, verified, metrics = validator.validate_citations(answer, valid_citations)
        assert is_valid is True
        assert len(verified) == 2
        assert metrics["precision"] == 1.0

    def test_hallucinated_chunk_rejection(self, validator, valid_citations):
        answer = "BTech CSE annual fee is ₹1,00,000 [chunk_fake_9999]."
        is_valid, verified, metrics = validator.validate_citations(answer, valid_citations)
        assert is_valid is False
        assert "chunk_fake_9999" in metrics.get("hallucinated_chunks", [])

    def test_hallucinated_source_file_rejection(self, validator, valid_citations):
        answer = "Official brochure confirms this [Source: fabricated_brochure_2026.pdf]."
        is_valid, verified, metrics = validator.validate_citations(answer, valid_citations)
        assert is_valid is False
        assert "fabricated_brochure_2026.pdf" in metrics.get("hallucinated_sources", [])

    def test_citation_formatted_representation(self, valid_citations):
        cit = valid_citations[0]
        formatted = cit.formatted_citation()
        assert "source_policy_soet.txt" in formatted
        assert "Table 15.1" in formatted
        assert "Page: 3" in formatted
        assert "chunk_soet_001" in formatted

