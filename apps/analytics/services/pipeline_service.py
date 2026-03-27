"""Service for application pipeline statistics."""

import logging

from django.core.cache import cache

from apps.analytics.selectors.dashboard_queries import (
    get_pipeline_stats as _query_pipeline_stats,
)

logger = logging.getLogger(__name__)

PIPELINE_STATS_CACHE_KEY = "analytics:pipeline_stats:{user_id}"
PIPELINE_STATS_CACHE_TTL = 60 * 10  # 10 minutes


def get_pipeline_stats(user) -> dict:
    """Get application pipeline statistics for a user."""
    cache_key = PIPELINE_STATS_CACHE_KEY.format(user_id=user.id)
    cached = cache.get(cache_key)
    if cached is not None:
        logger.debug("Pipeline stats cache hit for user %s", user.id)
        return cached

    logger.info("Computing pipeline stats for user %s", user.id)

    raw = _query_pipeline_stats(user)

    data = {
        "total_in_pipeline": raw["total_in_pipeline"],
        "conversion_rates": raw["conversion_rates"],
        "average_time_in_stage": raw["average_time_in_stage"],
        "weekly_applications": raw["weekly_applications"],
    }

    cache.set(cache_key, data, PIPELINE_STATS_CACHE_TTL)
    return data
