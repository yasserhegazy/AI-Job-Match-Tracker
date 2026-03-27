"""Cover letter generation engine."""

import logging

from django.conf import settings

from shared.ai.base import BaseLLMProvider
from shared.ai.cache import get_cached_response, set_cached_response
from shared.ai.config import get_model_config
from shared.ai.prompts.cover_letter import COVER_LETTER_SCHEMA, VALID_TONES, build_cover_letter_prompt
from shared.ai.retry import with_retry
from shared.ai.token_tracker import log_usage

logger = logging.getLogger(__name__)


class CoverLetterGenerator:
    """Generate personalised cover letters for job applications."""

    TASK_TYPE = "cover_letter"

    def __init__(self, provider: BaseLLMProvider) -> None:
        self._provider = provider
        self._config = get_model_config(self.TASK_TYPE)

    def generate(
        self,
        *,
        candidate_profile: dict,
        job_info: dict,
        tone: str = "professional",
        match_analysis: dict | None = None,
        user_id: int | str | None = None,
        force_refresh: bool = False,
    ) -> dict:
        """Generate a cover letter.

        Args:
            candidate_profile: Candidate background data.
            job_info: Job title, company, requirements, etc.
            tone: One of professional, enthusiastic, technical, conversational.
            match_analysis: Optional match analysis for personalisation.
            user_id: Optional user ID for usage tracking.
            force_refresh: Bypass cache if True.

        Returns:
            Dict with opening, relevantExperience, companyFit, callToAction,
            fullText, htmlFormatted, tone, wordCount.

        Raises:
            ValueError: If *tone* is not supported.
        """
        if tone not in VALID_TONES:
            raise ValueError(f"Invalid tone '{tone}'. Must be one of: {', '.join(VALID_TONES)}")

        messages = build_cover_letter_prompt(
            candidate_profile=candidate_profile,
            job_info=job_info,
            tone=tone,
            match_analysis=match_analysis,
        )

        if not force_refresh:
            cached = get_cached_response(
                messages=messages,
                model=self._config.model_name,
                temperature=self._config.temperature,
            )
            if cached is not None:
                logger.info("Cover letter cache hit")
                return cached

        result = with_retry(
            lambda: self._provider.complete_json(
                messages=messages,
                model=self._config.model_name,
                schema=COVER_LETTER_SCHEMA,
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
