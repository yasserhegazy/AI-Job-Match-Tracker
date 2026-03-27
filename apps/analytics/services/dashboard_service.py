"""Service for assembling the main dashboard overview."""

import logging

from django.core.cache import cache

from apps.analytics.selectors.dashboard_queries import (
    get_application_counts,
    get_applications_by_status,
    get_generation_counts,
    get_match_score_stats,
    get_recent_activity,
    get_total_jobs_tracked,
)

logger = logging.getLogger(__name__)

DASHBOARD_OVERVIEW_CACHE_KEY = "analytics:dashboard_overview:{user_id}"
DASHBOARD_OVERVIEW_CACHE_TTL = 60 * 5  # 5 minutes


def get_dashboard_overview(user) -> dict:
    """Get the main dashboard overview metrics for a user."""
    cache_key = DASHBOARD_OVERVIEW_CACHE_KEY.format(user_id=user.id)
    cached = cache.get(cache_key)
    if cached is not None:
        logger.debug("Dashboard overview cache hit for user %s", user.id)
        return cached

    logger.info("Computing dashboard overview for user %s", user.id)

    app_counts = get_application_counts(user)
    score_stats = get_match_score_stats(user)
    gen_counts = get_generation_counts(user)
    status_breakdown = get_applications_by_status(user)
    recent = get_recent_activity(user, limit=10)

    data = {
        "total_applications": app_counts["total"],
        "active_applications": app_counts["active"],
        "average_match_score": score_stats["average"],
        "total_jobs_tracked": get_total_jobs_tracked(user),
        "resume_versions_generated": gen_counts["resumes"],
        "cover_letters_generated": gen_counts["cover_letters"],
        "top_match_score": score_stats["top"],
        "applications_by_status": status_breakdown,
        "recent_activity": recent,
    }

    cache.set(cache_key, data, DASHBOARD_OVERVIEW_CACHE_TTL)
    return data
