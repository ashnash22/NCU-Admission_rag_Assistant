"""
test_prompt_enhancer.py — Automated Unit Tests for Phase 3 Prompt Enhancer & Detail Modes.
"""

import pytest
from scripts.task9.prompt_enhancer import (
    ENHANCED_SYSTEM_PROMPT_GROUNDED_RAG,
    build_enhanced_generation_prompt,
    build_repair_prompt,
)


class TestPromptEnhancer:

    def test_enhanced_system_prompt_directives(self):
        assert "DEEP & COMPLETE CONTEXT UTILIZATION" in ENHANCED_SYSTEM_PROMPT_GROUNDED_RAG
        assert "ANSWER EVERY PART OF THE QUERY" in ENHANCED_SYSTEM_PROMPT_GROUNDED_RAG
        assert "CONFLICT PRESERVATION" in ENHANCED_SYSTEM_PROMPT_GROUNDED_RAG
        assert "NEVER invent or hallucinate" in ENHANCED_SYSTEM_PROMPT_GROUNDED_RAG

    def test_build_enhanced_prompt_category_guidelines(self):
        prompt_elig = build_enhanced_generation_prompt(
            query="What is the eligibility for BTech?",
            evidence_text="[Evidence 1]",
            category="ELIGIBILITY",
            detail_mode="thorough",
        )
        assert "<synthesis_guidelines>" in prompt_elig
        assert "Minimum Educational Qualification" in prompt_elig
        assert "Mathematics and Physics are mandatory" in prompt_elig

        prompt_fee = build_enhanced_generation_prompt(
            query="What is the fee for MBA?",
            evidence_text="[Evidence 1]",
            category="FEE_STRUCTURE",
            detail_mode="exhaustive",
        )
        assert "exhaustive breakdown" in prompt_fee
        assert "tuition fees and any additional charges" in prompt_fee

    def test_build_repair_prompt_structure(self):
        missing = ["Minimum 50% aggregate in 10+2", "Physics and Mathematics compulsory"]
        repair = build_repair_prompt(
            query="What are the BTech requirements?",
            draft_answer="BTech is offered for 4 years.",
            missing_elements=missing,
            evidence_text="10+2 with PCM 50%",
        )
        assert "<draft_answer>" in repair
        assert "<missing_evidence_elements>" in repair
        assert "Minimum 50% aggregate in 10+2" in repair
        assert "Strict Rules for Repair" in repair
