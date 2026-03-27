"""Semantic match scorer — compares candidate profiles against job requirements."""

import logging

from django.conf import settings

from shared.ai.base import BaseLLMProvider
from shared.ai.cache import get_cached_response, set_cached_response
from shared.ai.config import get_model_config
from shared.ai.prompts.matching import SEMANTIC_SCORING_SCHEMA, build_semantic_scoring_prompt
from shared.ai.retry import with_retry
from shared.ai.token_tracker import log_usage

logger = logging.getLogger(__name__)


class SemanticScorer:
    """Score how well a candidate profile matches a set of job requirements."""

    TASK_TYPE = "semantic_scoring"

    def __init__(self, provider: BaseLLMProvider) -> None:
        self._provider = provider
        self._config = get_model_config(self.TASK_TYPE)

    def score(
        self,
        *,
        candidate_profile: dict,
        job_requirements: dict,
        user_id: int | str | None = None,
        force_refresh: bool = False,
    ) -> dict:
        """Produce a semantic match analysis.

        Args:
            candidate_profile: Skills, experience, education, projects.
            job_requirements: Parsed job requirements.
            user_id: Optional user ID for usage tracking.
            force_refresh: Bypass cache if True.

        Returns:
            Dict with overallScore, componentScores, evidence, strengths, gaps, summary.
        """
        messages = build_semantic_scoring_prompt(
            candidate_profile=candidate_profile,
            job_requirements=job_requirements,
        )

        if not force_refresh:
            cached = get_cached_response(
                messages=messages,
                model=self._config.model_name,
                temperature=self._config.temperature,
            )
            if cached is not None:
                logger.info("Semantic scoring cache hit")
                return cached

        result = with_retry(
            lambda: self._provider.complete_json(
                messages=messages,
                model=self._config.model_name,
                schema=SEMANTIC_SCORING_SCHEMA,
                temperature=self._config.temperature,
            )
        )

        # Clamp overall score to 0-100
        result["overallScore"] = max(0, min(100, result.get("overallScore", 0)))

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
