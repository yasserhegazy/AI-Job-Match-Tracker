import json
import logging

from django.conf import settings

from shared.ai.base import BaseLLMProvider, LLMResponse

logger = logging.getLogger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """LLM provider backed by the OpenAI API (GPT-4o family)."""

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or getattr(settings, "OPENAI_API_KEY", "")
        self._client = None

    @property
    def client(self):
        """Lazily initialise the OpenAI client."""
        if self._client is None:
            from openai import OpenAI

            if not self._api_key:
                raise RuntimeError("OPENAI_API_KEY is not configured. Set it in settings or the environment.")
            self._client = OpenAI(api_key=self._api_key)
        return self._client

    def complete(
        self,
        *,
        messages: list[dict],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: dict | None = None,
    ) -> LLMResponse:
        """Send a chat completion request to OpenAI.

        Args:
            messages: Chat messages.
            model: Model identifier (e.g. "gpt-4o").
            temperature: Sampling temperature.
            max_tokens: Maximum tokens for the response.
            response_format: Optional response format (e.g. {"type": "json_object"}).

        Returns:
            LLMResponse with the assistant's reply and usage stats.
        """
        from openai import APIError, APITimeoutError, RateLimitError

        kwargs: dict = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format is not None:
            kwargs["response_format"] = response_format

        try:
            response = self.client.chat.completions.create(**kwargs)
        except (RateLimitError, APITimeoutError, APIError):
            logger.exception("OpenAI API error during completion (model=%s)", model)
            raise

        usage = response.usage
        result = LLMResponse(
            content=response.choices[0].message.content or "",
            model=response.model,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            total_tokens=usage.total_tokens if usage else 0,
            raw_response=response.model_dump() if hasattr(response, "model_dump") else None,
        )

        logger.info(
            "OpenAI completion | model=%s tokens=%d (in=%d out=%d)",
            result.model,
            result.total_tokens,
            result.prompt_tokens,
            result.completion_tokens,
        )
        return result

    def complete_json(
        self,
        *,
        messages: list[dict],
        model: str,
        schema: dict,
        temperature: float = 0.3,
    ) -> dict:
        """Send a chat completion expecting structured JSON output.

        Uses OpenAI's ``json_schema`` response format to enforce structure.

        Args:
            messages: Chat messages.
            model: Model identifier.
            schema: JSON schema the output must conform to.
            temperature: Sampling temperature.

        Returns:
            Parsed JSON dict.
        """
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": schema.get("title", "response"),
                "strict": True,
                "schema": schema,
            },
        }

        llm_response = self.complete(
            messages=messages,
            model=model,
            temperature=temperature,
            response_format=response_format,
        )

        try:
            return json.loads(llm_response.content)
        except json.JSONDecodeError:
            logger.error("Failed to parse JSON from LLM response: %.200s", llm_response.content)
            raise
