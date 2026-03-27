"""AI-powered job description parser."""

import logging

from django.conf import settings

from shared.ai.base import BaseLLMProvider
from shared.ai.cache import get_cached_response, set_cached_response
from shared.ai.config import get_model_config
from shared.ai.parsers.output_validator import validate_llm_output
from shared.ai.prompts.job_parsing import JOB_PARSING_SCHEMA, build_job_parsing_prompt
from shared.ai.retry import with_retry
from shared.ai.token_tracker import log_usage

logger = logging.getLogger(__name__)


class JobParser:
    """Parse raw job description text into structured data using an LLM."""

    TASK_TYPE = "job_parsing"

    def __init__(self, provider: BaseLLMProvider) -> None:
        self._provider = provider
        self._config = get_model_config(self.TASK_TYPE)

    def parse(
        self,
        raw_content: str,
        *,
        user_id: int | str | None = None,
        force_refresh: bool = False,
    ) -> dict:
        """Parse a job posting into structured fields.

        Args:
            raw_content: Raw text of the job posting.
            user_id: Optional user ID for usage tracking.
            force_refresh: If True, bypass the cache.

        Returns:
            Dict with structured job data matching JOB_PARSING_SCHEMA.
        """
        messages = build_job_parsing_prompt(raw_content)

        if not force_refresh:
            cached = get_cached_response(
                messages=messages,
                model=self._config.model_name,
                temperature=self._config.temperature,
            )
            if cached is not None:
                logger.info("Job parsing cache hit")
                return cached

        result = with_retry(
            lambda: self._provider.complete_json(
                messages=messages,
                model=self._config.model_name,
                schema=JOB_PARSING_SCHEMA,
                temperature=self._config.temperature,
            )
        )

        # Validate and backfill missing fields
        result = self._ensure_defaults(result)

        errors = validate_llm_output(result, JOB_PARSING_SCHEMA)
        if errors:
            logger.warning("Job parser output validation issues: %s", errors)

        # Cache the result
        ttl = getattr(settings, "AI_CACHE_TTL", {}).get(self.TASK_TYPE, 86400)
        set_cached_response(
            messages=messages,
            model=self._config.model_name,
            temperature=self._config.temperature,
            response=result,
            ttl=ttl,
        )

        if user_id is not None:
            log_usage(
                user_id=user_id,
                task_type=self.TASK_TYPE,
                model=self._config.model_name,
                prompt_tokens=0,
                completion_tokens=0,
            )

        return result

    @staticmethod
    def _ensure_defaults(data: dict) -> dict:
        """Fill in default values for missing or null fields."""
        defaults = {
            "title": None,
            "companyName": None,
            "location": None,
            "workModel": None,
            "experienceLevel": None,
            "salary": None,
            "requiredSkills": [],
            "preferredSkills": [],
            "responsibilities": [],
            "requirements": [],
            "benefits": [],
            "description": None,
        }
        for key, default in defaults.items():
            if key not in data or data[key] is None and isinstance(default, list):
                data[key] = default if data.get(key) is None else data.get(key, default)
        return data
