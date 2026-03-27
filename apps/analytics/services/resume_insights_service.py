"""Service for resume improvement insights."""

import logging

from django.core.cache import cache

from apps.analytics.selectors.dashboard_queries import (
    get_resume_insights as _query_resume_insights,
)

logger = logging.getLogger(__name__)

RESUME_INSIGHTS_CACHE_KEY = "analytics:resume_insights:{user_id}"
RESUME_INSIGHTS_CACHE_TTL = 60 * 10  # 10 minutes


def get_resume_insights(user) -> dict:
    """Get resume improvement metrics for a user."""
    cache_key = RESUME_INSIGHTS_CACHE_KEY.format(user_id=user.id)
    cached = cache.get(cache_key)
    if cached is not None:
        logger.debug("Resume insights cache hit for user %s", user.id)
        return cached

    logger.info("Computing resume insights for user %s", user.id)

    data = _query_resume_insights(user)

    cache.set(cache_key, data, RESUME_INSIGHTS_CACHE_TTL)
    return data
