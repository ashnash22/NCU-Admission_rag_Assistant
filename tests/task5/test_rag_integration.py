"""
test_rag_integration.py — End-to-End RAG Integration Tests with Real Retrieval and Mocked LLM.

Covers Task 4 requirements:
1. Representative admission question:
   "What is the tuition fee for B.Tech Computer Science and Engineering for AY 2026–27?"
2. Real existing retrieval pipeline (ProductionRetrievalAdapter with BGE-M3 Dense + BM25 Hybrid).
3. Context assembly confirmation with provenance tags.
4. Mocked GeminiProvider generation (zero live API calls).
5. Citation and grounding validation pass-through.
6. Final response structure verification (GenerationResult dataclass).
7. Source metadata preservation (source_file, chunk_id, section, page).
8. Empty retrieval / out-of-scope query abstention behavior.
9. Mocked LLM provider failure handling (LLMTimeoutError / LLMProviderUnavailableError).
10. AdmissionApiService format_result / handle_query API contract compatibility.
"""

import pytest
import unittest.mock as mock
from google.genai import types

from scripts.task5.answer_generator import AnswerGenerator, STANDARD_ABSTENTION_MESSAGE
from scripts.task5.llm_provider import (
    GeminiProvider,
    LLMTimeoutError,
    LLMProviderUnavailableError,
)
from scripts.task3.embedding_model import BGEEmbeddingModel
from scripts.fresh_pipeline.retrieval_adapter import ProductionRetrievalAdapter
from src.api.service import AdmissionApiService

REPRESENTATIVE_QUESTION = "What is the tuition fee for B.Tech Computer Science and Engineering for AY 2026–27?"


@pytest.fixture(scope="module")
def shared_embedding_model():
    """Loads BGE-M3 model once for the module to minimize setup time."""
    return BGEEmbeddingModel()


@pytest.fixture(scope="module")
def production_retrieval(shared_embedding_model):
    """Initializes real production retrieval adapter (Qdrant + BM25)."""
    return ProductionRetrievalAdapter(embedding_model=shared_embedding_model)


def create_mocked_gemini(response_text: str, model_version: str = "gemini-3.1-flash-lite"):
    """Helper to construct a GeminiProvider with a mocked client response."""
    mock_client = mock.MagicMock()
    mock_resp = mock.MagicMock()
    mock_resp.text = response_text
    mock_resp.model_version = model_version
    mock_cand = mock.MagicMock()
    mock_cand.finish_reason = types.FinishReason.STOP
    mock_resp.candidates = [mock_cand]
    mock_usage = mock.MagicMock()
    mock_usage.prompt_token_count = 150
    mock_usage.candidates_token_count = 45
    mock_usage.total_token_count = 195
    mock_resp.usage_metadata = mock_usage
    mock_client.models.generate_content.return_value = mock_resp

    return GeminiProvider(
        api_key="mock-api-key-for-test",
        model_name=model_version,
        client=mock_client,
    )


class TestFullRAGIntegration:
    """Verifies end-to-end RAG pipeline from query to API response."""

    def test_e2e_representative_question_success(self, production_retrieval):
        """
        Executes end-to-end pipeline on representative question:
        Query -> Real Retrieval -> Context Assembly -> Mocked Gemini -> Citations -> Result
        """
        mocked_answer = (
            "According to the School of Engineering and Technology (SOET) Admission Policy for AY 2026-27 "
            "(Table 15.1), the annual fee for B.Tech Computer Science & Engineering (CSE) is ₹3,27,500, "
            "comprising a tuition fee of ₹2,62,000 and development fee of ₹65,500. Additionally, a refundable "
            "caution money of ₹10,000 is payable at admission [Source: source_policy_soet.txt, §Table 15.1, Page 13]."
        )
        mocked_llm = create_mocked_gemini(mocked_answer)

        generator = AnswerGenerator(
            retrieval_pipeline=production_retrieval,
            llm_provider=mocked_llm,
        )

        result = generator.generate_answer(REPRESENTATIVE_QUESTION)

        # 1. Verification of generation status
        assert result.abstained is False, f"Expected answer, but generator abstained: {result.abstention_reason}"
        assert result.category == "FEE_STRUCTURE"
        assert result.model_used == "gemini-3.1-flash-lite"
        assert result.provider_used == "GeminiProvider"

        # 2. Context assembly verification
        assert result.evidence_context_text is not None
        assert "source_policy_soet.txt" in result.evidence_context_text
        assert "Table 15.1" in result.evidence_context_text or "Table 16" in result.evidence_context_text

        # 3. Prompt verification
        assert result.prompt_sent_to_llm is not None
        assert "<retrieved_evidence>" in result.prompt_sent_to_llm
        assert "<category_guidelines>" in result.prompt_sent_to_llm
        assert REPRESENTATIVE_QUESTION in result.prompt_sent_to_llm

        # 4. Citations & Grounding verification
        assert len(result.citations) > 0
        first_cit = result.citations[0]
        assert first_cit.source_file == "source_policy_soet.txt"
        assert first_cit.chunk_id is not None
        assert result.grounding_score > 0.0

        # 5. Answer text traceability
        assert "₹3,27,500" in result.answer
        assert "source_policy_soet.txt" in result.answer

    def test_e2e_empty_or_unsupported_abstention(self, production_retrieval):
        """
        Verifies that out-of-scope or ungrounded queries trigger clean abstention
        without invoking the LLM provider.
        """
        mocked_llm = create_mocked_gemini("This should never be reached.")
        generator = AnswerGenerator(
            retrieval_pipeline=production_retrieval,
            llm_provider=mocked_llm,
        )

        unsupported_query = "What is the NEET cutoff and tuition fee for MBBS at NCU?"
        result = generator.generate_answer(unsupported_query)

        assert result.abstained is True
        assert STANDARD_ABSTENTION_MESSAGE in result.answer
        assert len(result.citations) == 0
        # Verify LLM was NOT called
        mocked_llm._client.models.generate_content.assert_not_called()

    def test_e2e_provider_failure_graceful_handling(self, production_retrieval):
        """
        Verifies that an LLM provider error (e.g. timeout or unavailability)
        is gracefully caught and returned as an abstained response.
        """
        mock_client = mock.MagicMock()
        mock_client.models.generate_content.side_effect = TimeoutError("Simulated client timeout")

        failing_gemini = GeminiProvider(
            api_key="mock-key",
            timeout=5,
            max_retries=0,
            client=mock_client,
        )

        generator = AnswerGenerator(
            retrieval_pipeline=production_retrieval,
            llm_provider=failing_gemini,
        )

        result = generator.generate_answer(REPRESENTATIVE_QUESTION)

        assert result.abstained is True
        assert STANDARD_ABSTENTION_MESSAGE in result.answer
        assert "timed out" in result.abstention_reason.lower() or "timeout" in result.abstention_reason.lower()

    def test_e2e_api_service_contract(self, production_retrieval):
        """
        Verifies that the backend API service (AdmissionApiService) produces
        the exact JSON response contract expected by the web frontend.
        """
        mocked_answer = (
            "The annual tuition fee for B.Tech CSE is ₹3,27,500 for AY 2026-27 "
            "[Source: source_policy_soet.txt, §Table 15.1, Page 13]."
        )
        mocked_llm = create_mocked_gemini(mocked_answer)

        service = AdmissionApiService(retrieval_pipeline=production_retrieval)
        service._global_generator.llm = mocked_llm

        api_response = service.handle_query(
            query=REPRESENTATIVE_QUESTION,
            programme="B.Tech CSE",
            top_k=5,
        )

        # Verify API dictionary schema
        assert "query" in api_response
        assert "answer" in api_response
        assert "category" in api_response
        assert "citations" in api_response
        assert "conflicts" in api_response
        assert "abstained" in api_response
        assert "grounding_score" in api_response
        assert "latency_ms" in api_response
        assert "model_used" in api_response
        assert "provider_used" in api_response

        assert api_response["query"] == REPRESENTATIVE_QUESTION
        assert api_response["abstained"] is False
        assert api_response["category"] == "FEE_STRUCTURE"
        assert len(api_response["citations"]) > 0
        assert api_response["citations"][0]["source_file"] == "source_policy_soet.txt"
        assert "chunk_id" in api_response["citations"][0]
        assert "section" in api_response["citations"][0]
