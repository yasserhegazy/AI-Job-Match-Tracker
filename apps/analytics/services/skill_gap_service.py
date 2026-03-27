"""Service for skill gap trend analytics."""

import logging

from django.core.cache import cache

from apps.analytics.selectors.dashboard_queries import (
    get_skill_gap_trends as _query_skill_gap_trends,
)

logger = logging.getLogger(__name__)

SKILL_GAP_CACHE_KEY = "analytics:skill_gap_trends:{user_id}"
SKILL_GAP_CACHE_TTL = 60 * 15  # 15 minutes


def get_skill_gap_trends(user) -> dict:
    """Get skill gap trend data for a user."""
    cache_key = SKILL_GAP_CACHE_KEY.format(user_id=user.id)
    cached = cache.get(cache_key)
    if cached is not None:
        logger.debug("Skill gap trends cache hit for user %s", user.id)
        return cached

    logger.info("Computing skill gap trends for user %s", user.id)

    raw = _query_skill_gap_trends(user)

    data = {
        "trends": raw["trends"],
        "total_gaps_identified": raw["total"],
        "most_common_gaps": raw["most_common"],
    }

    cache.set(cache_key, data, SKILL_GAP_CACHE_TTL)
    return data
