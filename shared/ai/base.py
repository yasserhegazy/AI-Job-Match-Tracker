from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class LLMResponse:
    """Standardized response from any LLM provider."""

    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    raw_response: dict | None = field(default=None, repr=False)


class BaseLLMProvider(ABC):
    """Abstract base class for LLM provider implementations."""

    @abstractmethod
    def complete(
        self,
        *,
        messages: list[dict],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: dict | None = None,
    ) -> LLMResponse:
        """Send a completion request to the LLM.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            model: Model identifier string.
            temperature: Sampling temperature (0.0–2.0).
            max_tokens: Maximum tokens in the completion.
            response_format: Optional response format specification.

        Returns:
            LLMResponse with content and token usage metadata.
        """
        ...

    @abstractmethod
    def complete_json(
        self,
        *,
        messages: list[dict],
        model: str,
        schema: dict,
        temperature: float = 0.3,
    ) -> dict:
        """Send a completion request expecting structured JSON output.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            model: Model identifier string.
            schema: JSON schema the response must conform to.
            temperature: Sampling temperature (0.0–2.0).

        Returns:
            Parsed JSON dict matching the provided schema.
        """
        ...
