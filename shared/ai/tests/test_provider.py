"""Tests for BaseLLMProvider and OpenAIProvider."""

import json
from unittest.mock import MagicMock, patch

import pytest

from shared.ai.base import BaseLLMProvider, LLMResponse
from shared.ai.openai_provider import OpenAIProvider


class TestLLMResponse:
    def test_dataclass_fields(self):
        resp = LLMResponse(
            content="Hello",
            model="gpt-4o",
            prompt_tokens=10,
            completion_tokens=5,
            total_tokens=15,
        )
        assert resp.content == "Hello"
        assert resp.model == "gpt-4o"
        assert resp.prompt_tokens == 10
        assert resp.completion_tokens == 5
        assert resp.total_tokens == 15
        assert resp.raw_response is None

    def test_raw_response_optional(self):
        resp = LLMResponse("hi", "m", 1, 1, 2, raw_response={"id": "123"})
        assert resp.raw_response == {"id": "123"}


class TestBaseLLMProvider:
    def test_cannot_instantiate(self):
        with pytest.raises(TypeError):
            BaseLLMProvider()


class TestOpenAIProvider:
    @patch("shared.ai.openai_provider.settings")
    def test_init_uses_settings_key(self, mock_settings):
        mock_settings.OPENAI_API_KEY = "sk-test-key"
        provider = OpenAIProvider()
        assert provider._api_key == "sk-test-key"

    def test_init_accepts_explicit_key(self):
        provider = OpenAIProvider(api_key="sk-explicit")
        assert provider._api_key == "sk-explicit"

    @patch("shared.ai.openai_provider.settings")
    def test_client_lazy_init_raises_without_key(self, mock_settings):
        mock_settings.OPENAI_API_KEY = ""
        provider = OpenAIProvider(api_key="")
        with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
            _ = provider.client

    def test_complete_calls_openai(self):
        provider = OpenAIProvider(api_key="sk-test")

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 50
        mock_usage.completion_tokens = 25
        mock_usage.total_tokens = 75

        mock_choice = MagicMock()
        mock_choice.message.content = "Generated text"

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_response.model = "gpt-4o"
        mock_response.model_dump.return_value = {"id": "resp-1"}

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        provider._client = mock_client

        result = provider.complete(
            messages=[{"role": "user", "content": "Hi"}],
            model="gpt-4o",
        )

        assert isinstance(result, LLMResponse)
        assert result.content == "Generated text"
        assert result.model == "gpt-4o"
        assert result.prompt_tokens == 50
        assert result.completion_tokens == 25
        assert result.total_tokens == 75
        mock_client.chat.completions.create.assert_called_once()

    def test_complete_json_parses_response(self):
        provider = OpenAIProvider(api_key="sk-test")

        expected_data = {"title": "Software Engineer", "company": "Acme"}

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 100
        mock_usage.completion_tokens = 50
        mock_usage.total_tokens = 150

        mock_choice = MagicMock()
        mock_choice.message.content = json.dumps(expected_data)

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_response.model = "gpt-4o-mini"
        mock_response.model_dump.return_value = {}

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        provider._client = mock_client

        schema = {"title": "test", "type": "object", "properties": {}}
        result = provider.complete_json(
            messages=[{"role": "user", "content": "Parse"}],
            model="gpt-4o-mini",
            schema=schema,
        )

        assert result == expected_data

    def test_complete_json_raises_on_invalid_json(self):
        provider = OpenAIProvider(api_key="sk-test")

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 10
        mock_usage.completion_tokens = 5
        mock_usage.total_tokens = 15

        mock_choice = MagicMock()
        mock_choice.message.content = "not valid json"

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_response.model = "gpt-4o"
        mock_response.model_dump.return_value = {}

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        provider._client = mock_client

        with pytest.raises(json.JSONDecodeError):
            provider.complete_json(
                messages=[{"role": "user", "content": "test"}],
                model="gpt-4o",
                schema={"title": "t", "type": "object", "properties": {}},
            )
