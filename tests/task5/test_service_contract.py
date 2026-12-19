"""
test_service_contract.py — Comprehensive API Contract Verification for AdmissionApiService.

Verifies Task 2 requirements:
1. handle_query request processing and response structure
2. Field verification: query, answer, category, citations, conflicts, abstained, grounding_score, latency_ms
3. Sources/citations metadata preservation (source_file, chunk_id, section, page)
4. Empty / out-of-scope question abstention behavior
5. Provider failure error handling (mocked LLMTimeoutError)
6. Stateful conversation turn handling (handle_conversation)
7. Session memory reset (reset_session)
8. Health status report (/health payload equivalent)
9. Service information & endpoints (/api/v1/info payload equivalent)
10. Operational metrics reporting (/api/v1/metrics payload equivalent)

NOTE: Zero live Gemini generation calls are performed. All LLM calls are mocked.
"""

import pytest
import unittest.mock as mock
from google.genai import types

from src.api.service import AdmissionApiService
from scripts.task5.llm_provider import GeminiProvider, LLMTimeoutError
from scripts.task3.embedding_model import BGEEmbeddingModel
from scripts.fresh_pipeline.retrieval_adapter import ProductionRetrievalAdapter

REPRESENTATIVE_QUESTION = "What is the tuition fee for B.Tech Computer Science and Engineering for AY 2026–27?"


@pytest.fixture(scope="module")
def shared_embedding():
    return BGEEmbeddingModel()


@pytest.fixture(scope="module")
def shared_retrieval(shared_embedding):
    return ProductionRetrievalAdapter(embedding_model=shared_embedding)


def create_mock_llm(answer_text: str):
    mock_client = mock.MagicMock()
    mock_resp = mock.MagicMock()
    mock_resp.text = answer_text
    mock_resp.model_version = "gemini-3.1-flash-lite"
    mock_cand = mock.MagicMock()
    mock_cand.finish_reason = types.FinishReason.STOP
    mock_resp.candidates = [mock_cand]
    mock_usage = mock.MagicMock()
    mock_usage.prompt_token_count = 150
    mock_usage.candidates_token_count = 50
    mock_usage.total_token_count = 200
    mock_resp.usage_metadata = mock_usage
    mock_client.models.generate_content.return_value = mock_resp

    return GeminiProvider(
        api_key="mock-key-for-contract-tests",
        model_name="gemini-3.1-flash-lite",
        client=mock_client,
    )


class TestAdmissionApiServiceContract:
    """Verifies all service-layer API contracts matching the frontend expectations."""

    def test_query_contract_structure(self, shared_retrieval):
        """Verifies POST /api/v1/query response structure on representative inquiry."""
        mocked_answer = (
            "The annual fee for B.Tech CSE for AY 2026-27 is ₹3,27,500, with ₹2,62,000 tuition fee "
            "and ₹65,500 development fee [Source: source_policy_soet.txt, §Table 15.1, Page 13]."
        )
        mock_llm = create_mock_llm(mocked_answer)

        service = AdmissionApiService(retrieval_pipeline=shared_retrieval)
        service._global_generator.llm = mock_llm

        res = service.handle_query(
            query=REPRESENTATIVE_QUESTION,
            programme="B.Tech CSE",
            top_k=5,
        )

        # Field existence
        required_fields = [
            "query", "answer", "category", "citations", "conflicts",
            "abstained", "abstention_reason", "grounding_score", "latency_ms",
            "model_used", "provider_used"
        ]
        for field in required_fields:
            assert field in res, f"Missing required field in API contract: '{field}'"

        # Field types and values
        assert res["query"] == REPRESENTATIVE_QUESTION
        assert res["abstained"] is False
        assert res["category"] == "FEE_STRUCTURE"
        assert "₹3,27,500" in res["answer"]
        assert res["grounding_score"] > 0.0
        assert res["latency_ms"] >= 0.0
        assert res["model_used"] == "gemini-3.1-flash-lite"
        assert res["provider_used"] == "GeminiProvider"

        # Citation structure
        assert isinstance(res["citations"], list)
        assert len(res["citations"]) > 0
        cit = res["citations"][0]
        assert "source_file" in cit
        assert "section" in cit
        assert "page" in cit
        assert "chunk_id" in cit
        assert cit["source_file"] == "source_policy_soet.txt"

    def test_empty_or_unsupported_query_abstention(self, shared_retrieval):
        """Verifies abstention behavior on out-of-scope questions."""
        mock_llm = create_mock_llm("Should not be called")
        service = AdmissionApiService(retrieval_pipeline=shared_retrieval)
        service._global_generator.llm = mock_llm

        res = service.handle_query(query="What is the MBBS admission fee at NCU?")

        assert res["abstained"] is True
        assert "could not find sufficient verified information" in res["answer"]
        assert len(res["citations"]) == 0
        mock_llm._client.models.generate_content.assert_not_called()

    def test_provider_failure_graceful_response(self, shared_retrieval):
        """Verifies service behavior when LLM provider raises a timeout or error."""
        failing_client = mock.MagicMock()
        failing_client.models.generate_content.side_effect = TimeoutError("Request timed out")

        failing_llm = GeminiProvider(
            api_key="mock-key",
            timeout=5,
            max_retries=0,
            client=failing_client,
        )

        service = AdmissionApiService(retrieval_pipeline=shared_retrieval)
        service._global_generator.llm = failing_llm

        res = service.handle_query(query=REPRESENTATIVE_QUESTION)

        assert res["abstained"] is True
        assert "could not find sufficient verified information" in res["answer"]
        assert "timed out" in res["abstention_reason"].lower() or "timeout" in res["abstention_reason"].lower()

    def test_conversation_contract_structure(self, shared_retrieval):
        """Verifies stateful POST /api/v1/conversation contract and turn tracking."""
        mock_llm = create_mock_llm("Eligibility for BTech CSE is 60% in 10+2.")
        service = AdmissionApiService(retrieval_pipeline=shared_retrieval)

        session_id = "test-session-12345"
        gen = service.get_session_generator(session_id)
        gen.llm = mock_llm

        res = service.handle_conversation(
            session_id=session_id,
            message="What is the eligibility for BTech CSE?",
            programme="B.Tech CSE",
        )

        # Multi-turn specific fields
        assert "session_id" in res
        assert res["session_id"] == session_id
        assert "turn_count" in res
        assert res["turn_count"] == 1
        assert "active_programme" in res

    def test_session_reset(self, shared_retrieval):
        """Verifies POST /api/v1/session/reset cleans up session memory."""
        service = AdmissionApiService(retrieval_pipeline=shared_retrieval)
        session_id = "test-session-to-reset"
        service.get_session_generator(session_id)
        assert session_id in service._sessions

        reset_ok = service.reset_session(session_id)
        assert reset_ok is True
        assert session_id not in service._sessions

    def test_health_status_contract(self, shared_retrieval):
        """Verifies GET /health response payload structure."""
        service = AdmissionApiService(retrieval_pipeline=shared_retrieval)
        health = service.get_health_status()

        assert "status" in health
        assert health["status"] == "HEALTHY"
        assert "version" in health
        assert "uptime_seconds" in health
        assert "subsystems" in health
        assert isinstance(health["subsystems"], dict)
        assert health["subsystems"].get("task4_retrieval_engine") == "OPERATIONAL"
        assert health["subsystems"].get("task5_grounded_synthesis") == "OPERATIONAL"

    def test_service_info_contract(self, shared_retrieval):
        """Verifies GET /api/v1/info response payload structure."""
        service = AdmissionApiService(retrieval_pipeline=shared_retrieval)
        info = service.get_service_info()

        assert "name" in info
        assert "institution" in info
        assert "version" in info
        assert "supported_schools" in info
        assert "endpoints" in info
        assert len(info["supported_schools"]) >= 3
        assert any("soet" in s.lower() or "engineering" in s.lower() for s in info["supported_schools"])

    def test_operational_metrics_contract(self, shared_retrieval):
        """Verifies GET /api/v1/metrics response payload structure."""
        service = AdmissionApiService(retrieval_pipeline=shared_retrieval)
        metrics = service.get_metrics()

        assert "uptime_seconds" in metrics
        assert "total_requests" in metrics
        assert "failed_requests" in metrics
        assert "requests_per_second" in metrics
        assert "active_sessions" in metrics
        assert "latency_ms" in metrics
        assert "p50" in metrics["latency_ms"]
        assert "p95" in metrics["latency_ms"]
        assert "p99" in metrics["latency_ms"]
