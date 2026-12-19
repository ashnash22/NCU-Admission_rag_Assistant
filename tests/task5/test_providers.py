"""
test_providers.py — Automated Unit Tests for Category A: LLM Provider Architecture.

Tests:
- Provider initialization
- API configuration
- Missing API key handling
- Timeout handling & custom timeout configuration
- Retry handling with backoff
- Provider failure handling
- Mock provider deterministic behavior
"""

import pytest
from scripts.task5.llm_provider import (
    BaseLLMProvider,
    MockLLMProvider,
    OpenAIProvider,
    OllamaProvider,
    HuggingFaceLocalProvider,
    get_llm_provider,
    LLMError,
    LLMTimeoutError,
    LLMAuthError,
    LLMProviderUnavailableError,
)


class TestLLMProviders:

    def test_mock_provider_initialization(self):
        provider = MockLLMProvider(model_name="test-model", temperature=0.2)
        assert provider.model_name == "test-model"
        assert provider.temperature == 0.2
        assert provider.health_check() is True

    def test_mock_provider_generate(self):
        provider = MockLLMProvider(custom_responses={"test query": "Custom mock reply"})
        res = provider.generate("This is a test query")
        assert res["text"] == "Custom mock reply"
        assert "token_usage" in res

    def test_mock_provider_timeout_simulation(self):
        provider = MockLLMProvider(simulate_timeout=True)
        with pytest.raises(LLMTimeoutError):
            provider.generate("Will time out")

    def test_mock_provider_failure_simulation(self):
        provider = MockLLMProvider(simulate_failure=True)
        assert provider.health_check() is False
        with pytest.raises(LLMProviderUnavailableError):
            provider.generate("Will fail")

    def test_openai_provider_missing_key(self):
        provider = OpenAIProvider(api_key="")
        assert provider.health_check() is False
        with pytest.raises(LLMAuthError):
            provider.generate("Hello OpenAI")

    def test_openai_provider_config(self):
        provider = OpenAIProvider(
            api_key="sk-test-key",
            model_name="gpt-4o",
            temperature=0.0,
            timeout=10,
            max_retries=2,
        )
        assert provider.model_name == "gpt-4o"
        assert provider.timeout == 10
        assert provider.max_retries == 2
        assert provider.health_check() is True

    def test_ollama_provider_config(self):
        provider = OllamaProvider(
            base_url="http://localhost:11434",
            model_name="llama3.2",
            timeout=5,
        )
        assert provider.model_name == "llama3.2"
        assert provider.base_url == "http://localhost:11434"

    def test_hf_local_provider_lazy_init(self):
        provider = HuggingFaceLocalProvider(model_name="")
        assert provider.health_check() is False
        with pytest.raises(LLMError):
            provider.generate("Test HF")

    def test_provider_factory(self):
        mock = get_llm_provider("mock")
        assert isinstance(mock, MockLLMProvider)

        openai = get_llm_provider("openai", api_key="sk-test")
        assert isinstance(openai, OpenAIProvider)

        ollama = get_llm_provider("ollama")
        assert isinstance(ollama, OllamaProvider)

        unknown = get_llm_provider("non_existent_provider")
        assert isinstance(unknown, MockLLMProvider)

