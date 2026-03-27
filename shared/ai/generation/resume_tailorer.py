"""Resume tailoring engine — rewrites resume sections for a target job."""

import logging

from django.conf import settings

from shared.ai.base import BaseLLMProvider
from shared.ai.cache import get_cached_response, set_cached_response
from shared.ai.config import get_model_config
from shared.ai.prompts.resume_tailoring import RESUME_TAILORING_SCHEMA, build_resume_tailoring_prompt
from shared.ai.retry import with_retry
from shared.ai.token_tracker import log_usage

logger = logging.getLogger(__name__)


class ResumeTailorer:
    """Generate tailored resume sections for a specific job."""

    TASK_TYPE = "resume_tailoring"

    def __init__(self, provider: BaseLLMProvider) -> None:
        self._provider = provider
        self._config = get_model_config(self.TASK_TYPE)

    def tailor(
        self,
        *,
        resume_data: dict,
        job_requirements: dict,
        match_analysis: dict | None = None,
        user_id: int | str | None = None,
        force_refresh: bool = False,
    ) -> dict:
        """Tailor resume sections to match a target job.

        Args:
            resume_data: Candidate's base resume data (sections, bullets, skills).
            job_requirements: Parsed job requirements.
            match_analysis: Optional prior match analysis for additional context.
            user_id: Optional user ID for usage tracking.
            force_refresh: Bypass cache if True.

        Returns:
            Dict with summary, experience, skills (each with original/tailored/changes),
            and additionalSuggestions.
        """
        messages = build_resume_tailoring_prompt(
            resume_data=resume_data,
            job_requirements=job_requirements,
            match_analysis=match_analysis,
        )

        if not force_refresh:
            cached = get_cached_response(
                messages=messages,
                model=self._config.model_name,
                temperature=self._config.temperature,
            )
            if cached is not None:
                logger.info("Resume tailoring cache hit")
                return cached

        result = with_retry(
            lambda: self._provider.complete_json(
                messages=messages,
                model=self._config.model_name,
                schema=RESUME_TAILORING_SCHEMA,
                temperature=self._config.temperature,
            )
        )

        ttl = getattr(settings, "AI_CACHE_TTL", {}).get(self.TASK_TYPE, 3600)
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
