"""
test_gemini_provider.py — Targeted Unit Tests for Gemini Provider Integration (Step 1).

Tests:
- GeminiProvider initialization with custom parameters and defaults
- Health check behavior (API key present vs absent)
- Missing API key raises LLMAuthError on generation
- Successful generation using mocked SDK client (verifying text, model, token_usage, finish_reason)
- Correct configuration propagation (system_instruction, temperature, max_tokens)
- Authentication errors (401/403/invalid key) mapped to LLMAuthError
- Transient rate limits (429) retried successfully
- Server errors (500/503) exhausted and mapped to LLMProviderUnavailableError
- Request timeouts mapped to LLMTimeoutError
- Graceful handling of empty or blocked candidate responses
- Provider factory creation via get_llm_provider("gemini")

NOTE: All tests are strictly offline and unit-mocked. Zero real API calls are performed.
"""

import pytest
import unittest.mock as mock
from google.genai import types, errors

from scripts.task5.llm_provider import (
    GeminiProvider,
    get_llm_provider,
    LLMError,
    LLMAuthError,
    LLMTimeoutError,
    LLMProviderUnavailableError,
)


class TestGeminiProvider:
    """Targeted unit tests for GeminiProvider with mocked Google Gen AI SDK."""

    def test_gemini_provider_init_custom_params(self):
        """Verify custom parameter initialization."""
        provider = GeminiProvider(
            api_key="test-api-key",
            model_name="gemini-2.5-flash",
            temperature=0.2,
            max_tokens=1024,
            timeout=30,
            max_retries=2,
            retry_delay=0.1,
        )
        assert provider.model_name == "gemini-2.5-flash"
        assert provider.temperature == 0.2
        assert provider.max_tokens == 1024
        assert provider.timeout == 30
        assert provider.max_retries == 2
        assert provider.retry_delay == 0.1
        assert provider.health_check() is True

    def test_gemini_provider_missing_key(self):
        """Verify provider behavior when API key is empty or missing."""
        provider = GeminiProvider(api_key="")
        assert provider.health_check() is False
        with pytest.raises(LLMAuthError) as exc_info:
            provider.generate("What are admission requirements?")
        assert "GEMINI_API_KEY is not configured" in str(exc_info.value)

    def test_gemini_provider_generate_success_mocked(self):
        """Verify successful generation and response parsing with mocked SDK."""
        mock_client = mock.MagicMock()

        # Build mock response
        mock_response = mock.MagicMock()
        mock_response.text = "Admission requires 60% aggregate in qualifying examination."
        mock_response.model_version = "gemini-2.5-flash-001"

        mock_candidate = mock.MagicMock()
        mock_candidate.finish_reason = types.FinishReason.STOP
        mock_response.candidates = [mock_candidate]

        mock_usage = mock.MagicMock()
        mock_usage.prompt_token_count = 25
        mock_usage.candidates_token_count = 12
        mock_usage.total_token_count = 37
        mock_response.usage_metadata = mock_usage

        mock_client.models.generate_content.return_value = mock_response

        provider = GeminiProvider(
            api_key="test-key",
            model_name="gemini-2.5-flash",
            temperature=0.1,
            max_tokens=500,
            client=mock_client,
        )

        result = provider.generate(
            prompt="What is the minimum percentage for BTech?",
            system_prompt="You are an NCU admissions counselor.",
        )

        # Verify call arguments
        mock_client.models.generate_content.assert_called_once()
        call_kwargs = mock_client.models.generate_content.call_args[1]
        assert call_kwargs["model"] == "gemini-2.5-flash"
        assert call_kwargs["contents"] == "What is the minimum percentage for BTech?"

        config = call_kwargs["config"]
        assert config.system_instruction == "You are an NCU admissions counselor."
        assert config.temperature == 0.1
        assert config.max_output_tokens == 500

        # Verify return structure
        assert result["text"] == "Admission requires 60% aggregate in qualifying examination."
        assert result["model"] == "gemini-2.5-flash-001"
        assert result["finish_reason"] == "STOP"
        assert result["token_usage"] == {
            "prompt_tokens": 25,
            "completion_tokens": 12,
            "total_tokens": 37,
        }

    def test_gemini_provider_auth_error_handling(self):
        """Verify HTTP 401/403 or invalid API key maps to LLMAuthError."""
        mock_client = mock.MagicMock()
        api_err = errors.APIError(403, {"error": {"message": "API key not valid. Please pass a valid API key."}})
        mock_client.models.generate_content.side_effect = api_err

        provider = GeminiProvider(api_key="invalid-key", client=mock_client)
        with pytest.raises(LLMAuthError) as exc_info:
            provider.generate("Test query")
        assert "Gemini authentication failed" in str(exc_info.value)

    def test_gemini_provider_rate_limit_retry(self):
        """Verify HTTP 429 rate limit is retried and succeeds."""
        mock_client = mock.MagicMock()

        rate_limit_err = errors.APIError(429, {"error": {"message": "Resource has been exhausted"}})

        mock_response = mock.MagicMock()
        mock_response.text = "Answer after retry"
        mock_response.model_version = "gemini-2.5-flash"
        mock_cand = mock.MagicMock()
        mock_cand.finish_reason = types.FinishReason.STOP
        mock_response.candidates = [mock_cand]
        mock_response.usage_metadata = None

        # Fails once with 429, succeeds on second attempt
        mock_client.models.generate_content.side_effect = [rate_limit_err, mock_response]

        provider = GeminiProvider(
            api_key="test-key",
            max_retries=2,
            retry_delay=0.01,
            client=mock_client,
        )

        result = provider.generate("Test prompt")
        assert result["text"] == "Answer after retry"
        assert mock_client.models.generate_content.call_count == 2

    def test_gemini_provider_server_error_exhaustion(self):
        """Verify 500-series server errors exhaust retries and map to LLMProviderUnavailableError."""
        mock_client = mock.MagicMock()
        server_err = errors.APIError(503, {"error": {"message": "The service is temporarily unavailable"}})
        mock_client.models.generate_content.side_effect = server_err

        provider = GeminiProvider(
            api_key="test-key",
            max_retries=2,
            retry_delay=0.01,
            client=mock_client,
        )

        with pytest.raises(LLMProviderUnavailableError) as exc_info:
            provider.generate("Test prompt")
        assert "Failed to communicate with Gemini after 2 retries" in str(exc_info.value)
        assert mock_client.models.generate_content.call_count == 3  # initial + 2 retries

    def test_gemini_provider_timeout_handling(self):
        """Verify timeout during SDK call maps to LLMTimeoutError."""
        mock_client = mock.MagicMock()
        mock_client.models.generate_content.side_effect = TimeoutError("Connection timed out")

        provider = GeminiProvider(
            api_key="test-key",
            timeout=5,
            max_retries=1,
            retry_delay=0.01,
            client=mock_client,
        )

        with pytest.raises(LLMTimeoutError) as exc_info:
            provider.generate("Test prompt")
        assert "timed out after 5s" in str(exc_info.value)

    def test_gemini_provider_empty_candidates_handling(self):
        """Verify graceful return when response has no text or is filtered."""
        mock_client = mock.MagicMock()
        mock_response = mock.MagicMock()
        mock_response.text = None
        mock_candidate = mock.MagicMock()
        mock_candidate.finish_reason = types.FinishReason.SAFETY
        mock_candidate.content = None
        mock_response.candidates = [mock_candidate]
        mock_response.usage_metadata = None
        mock_response.model_version = "gemini-2.5-flash"

        mock_client.models.generate_content.return_value = mock_response

        provider = GeminiProvider(api_key="test-key", client=mock_client)
        result = provider.generate("Sensitive prompt")

        assert result["text"] == ""
        assert result["finish_reason"] == "SAFETY"
        assert result["token_usage"] == {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    def test_factory_creates_gemini_provider(self):
        """Verify factory returns GeminiProvider when requested."""
        p_gemini = get_llm_provider("gemini", api_key="test-key")
        assert isinstance(p_gemini, GeminiProvider)

        p_google = get_llm_provider("google", api_key="test-key")
        assert isinstance(p_google, GeminiProvider)

    @mock.patch("time.sleep")
    def test_gemini_provider_no_sleep_after_final_failure(self, mock_sleep):
        """Verify provider does NOT sleep after the final failed attempt."""
        mock_client = mock.MagicMock()
        server_err = errors.APIError(503, {"error": {"message": "Service unavailable"}})
        mock_client.models.generate_content.side_effect = server_err

        provider = GeminiProvider(
            api_key="test-key",
            max_retries=2,
            retry_delay=0.05,
            client=mock_client,
        )

        with pytest.raises(LLMProviderUnavailableError):
            provider.generate("Test prompt")

        # 1 initial + 2 retries = 3 total API calls
        assert mock_client.models.generate_content.call_count == 3
        # Exactly 2 sleeps (after call 1 and call 2); ZERO sleep after call 3 (final attempt)
        assert mock_sleep.call_count == 2
        mock_sleep.assert_has_calls([mock.call(0.05), mock.call(0.10)])

    def test_gemini_provider_retry_logging_accuracy(self, caplog):
        """Verify retry logging formats 'retry N/M' accurately without 'attempt 4/3' anomalies."""
        mock_client = mock.MagicMock()
        server_err = errors.APIError(503, {"error": {"message": "High demand"}})
        mock_client.models.generate_content.side_effect = server_err

        provider = GeminiProvider(
            api_key="test-key",
            max_retries=2,
            retry_delay=0.001,
            client=mock_client,
        )

        with caplog.at_level("WARNING"):
            with pytest.raises(LLMProviderUnavailableError):
                provider.generate("Test prompt")

        messages = [record.message for record in caplog.records]
        assert any("retry 1/2" in msg for msg in messages)
        assert any("retry 2/2" in msg for msg in messages)
        assert any("Max retries (2) reached" in msg for msg in messages)
        # Ensure no off-by-one or incorrect retry-count messages
        assert not any("attempt 3/2" in msg for msg in messages)
        assert not any("attempt 4/3" in msg for msg in messages)

    def test_service_session_lock_concurrent_rejection(self):
        """Verify that concurrent requests on the same session are rejected gracefully without duplicate generation."""
        from src.api.service import AdmissionApiService

        mock_retrieval = mock.MagicMock()
        service = AdmissionApiService(retrieval_pipeline=mock_retrieval)

        session_id = "test-concurrent-session"
        lock = service.get_session_lock(session_id)
        # Simulate active request holding the session lock
        assert lock.acquire(blocking=False) is True

        try:
            # Overlapping request arrives while lock is held
            res = service.handle_conversation(session_id=session_id, message="Overlapping inquiry")
            assert res["abstained"] is True
            assert res["abstention_reason"] == "CONCURRENT_REQUEST_REJECTED"
            assert "already being processed" in res["answer"]
        finally:
            lock.release()
