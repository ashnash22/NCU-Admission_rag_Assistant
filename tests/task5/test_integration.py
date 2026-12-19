"""
test_integration.py — Integration Tests Connecting Task 5 Answer Generation to Task 4 Pipeline.

Marked with @pytest.mark.integration (requires loading BAAI/bge-m3 embedding model).
Verifies:
- End-to-end question answering through real Qdrant vectors and Task 4 hybrid retrieval.
- Accurate citation generation matching indexed Qdrant chunks.
- Verification of conflict preservation in real retrieved payloads.
"""

import os
import pytest

from scripts.task5.answer_generator import AnswerGenerator
from scripts.task5.llm_provider import MockLLMProvider


@pytest.mark.integration
class TestTask5Integration:

    @pytest.fixture(scope="class")
    def real_pipeline(self):
        from scripts.task3.embedding_model import BGEEmbeddingModel
        from scripts.fresh_pipeline.retrieval_adapter import ProductionRetrievalAdapter
        emb = BGEEmbeddingModel()
        return ProductionRetrievalAdapter(embedding_model=emb)

    @pytest.fixture(scope="class")
    def generator(self, real_pipeline):
        return AnswerGenerator(
            retrieval_pipeline=real_pipeline,
            llm_provider=MockLLMProvider(),
        )

    def test_e2e_btech_cse_eligibility(self, generator):
        res = generator.generate_answer("What is the eligibility for BTech CSE?")
        assert res.abstained is False
        assert len(res.citations) > 0
        assert any("soet" in c.source_file.lower() for c in res.citations)

    def test_e2e_btech_cse_fee_grounded(self, generator):
        res = generator.generate_answer("What is the annual fee for BTech CSE?")
        assert res.abstained is False
        assert res.conflicts == []
        assert "3,27,500" in res.answer
        assert "2,95,000" not in res.answer

    def test_e2e_unsupported_abstention(self, generator):
        res = generator.generate_answer("What is the NEET score required for MBBS at NCU?")
        assert res.abstained is True
        assert "sufficient verified information" in res.answer

