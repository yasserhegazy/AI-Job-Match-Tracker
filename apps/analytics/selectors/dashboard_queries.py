"""Aggregation queries across apps for analytics dashboard."""

import logging
from collections import Counter
from datetime import timedelta

from django.db.models import Avg, Count, Max, Min, Q
from django.utils import timezone

logger = logging.getLogger(__name__)


def _get_model(app_label, model_name):
    """Get a model by app_label and model_name, returning None if unavailable."""
    try:
        from django.apps import apps

        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


# ---------------------------------------------------------------------------
# Dashboard overview queries
# ---------------------------------------------------------------------------


def get_application_counts(user):
    """Get total and active application counts for a user."""
    Application = _get_model("applications", "Application")
    if Application is None:
        return {"total": 0, "active": 0}

    qs = Application.objects.filter(user=user)
    total = qs.count()
    active = qs.exclude(
        status__in=["rejected", "withdrawn"],
    ).filter(is_archived=False).count()
    return {"total": total, "active": active}


def get_applications_by_status(user):
    """Get application count grouped by status."""
    Application = _get_model("applications", "Application")
    if Application is None:
        return {}

    rows = (
        Application.objects.filter(user=user)
        .values("status")
        .annotate(count=Count("id"))
        .order_by("status")
    )
    return {row["status"]: row["count"] for row in rows}


def get_match_score_stats(user):
    """Get average and top match scores from job analyses."""
    JobAnalysis = _get_model("matching", "JobAnalysis")
    if JobAnalysis is None:
        return {"average": None, "top": None}

    stats = JobAnalysis.objects.filter(
        user=user, overall_score__isnull=False
    ).aggregate(
        average=Avg("overall_score"),
        top=Max("overall_score"),
    )
    return {
        "average": round(float(stats["average"]), 1) if stats["average"] is not None else None,
        "top": round(float(stats["top"]), 1) if stats["top"] is not None else None,
    }


def get_total_jobs_tracked(user):
    """Get total job postings the user is tracking."""
    JobPosting = _get_model("jobs", "JobPosting")
    if JobPosting is None:
        return 0
    return JobPosting.objects.filter(user=user).count()


def get_generation_counts(user):
    """Get counts of generated resume versions and cover letters."""
    ResumeVersion = _get_model("generation", "ResumeVersion")
    CoverLetter = _get_model("generation", "CoverLetter")

    resume_count = 0
    cover_letter_count = 0

    if ResumeVersion is not None:
        resume_count = ResumeVersion.objects.filter(user=user).count()
    if CoverLetter is not None:
        cover_letter_count = CoverLetter.objects.filter(user=user).count()

    return {"resumes": resume_count, "cover_letters": cover_letter_count}


def get_recent_activity(user, limit=10):
    """Pull recent activity from multiple sources."""
    activities = []
    now = timezone.now()
    cutoff = now - timedelta(days=30)

    # Recent job analyses
    JobAnalysis = _get_model("matching", "JobAnalysis")
    if JobAnalysis is not None:
        try:
            analyses = (
                JobAnalysis.objects.filter(user=user, created_at__gte=cutoff)
                .select_related("job_posting")
                .order_by("-created_at")[:limit]
            )
            for a in analyses:
                job_title = getattr(a.job_posting, "title", "Unknown") or "Unknown"
                company = getattr(a.job_posting, "company_name", "") or ""
                desc = f"Analysis for {job_title}"
                if company:
                    desc += f" at {company}"
                desc += " completed"
                activities.append({
                    "type": "analysis_completed",
                    "description": desc,
                    "timestamp": a.created_at,
                    "resource_id": str(a.id),
                    "resource_type": "analysis",
                })
        except Exception:
            logger.exception("Error fetching recent analyses")

    # Recent applications
    Application = _get_model("applications", "Application")
    if Application is not None:
        try:
            apps_qs = (
                Application.objects.filter(user=user, created_at__gte=cutoff)
                .select_related("job_posting")
                .order_by("-created_at")[:limit]
            )
            for app in apps_qs:
                job_title = getattr(app.job_posting, "title", "Unknown") or "Unknown"
                company = getattr(app.job_posting, "company_name", "") or ""
                desc = f"Applied to {job_title}"
                if company:
                    desc += f" at {company}"
                activities.append({
                    "type": "application_created",
                    "description": desc,
                    "timestamp": app.created_at,
                    "resource_id": str(app.id),
                    "resource_type": "application",
                })
        except Exception:
            logger.exception("Error fetching recent applications")

    # Recent resume version generations
    ResumeVersion = _get_model("generation", "ResumeVersion")
    if ResumeVersion is not None:
        try:
            versions = (
                ResumeVersion.objects.filter(user=user, created_at__gte=cutoff)
                .order_by("-created_at")[:limit]
            )
            for v in versions:
                label = v.version_label or "Untitled"
                activities.append({
                    "type": "resume_generated",
                    "description": f"Resume version generated: {label}",
                    "timestamp": v.created_at,
                    "resource_id": str(v.id),
                    "resource_type": "resume_version",
                })
        except Exception:
            logger.exception("Error fetching recent resume versions")

    activities.sort(key=lambda x: x["timestamp"], reverse=True)
    return activities[:limit]


# ---------------------------------------------------------------------------
# Skill gap queries
# ---------------------------------------------------------------------------


def get_skill_gap_trends(user):
    """Get skill gap trends across all job analyses.

    Uses JobAnalysisGap which has: title, description, severity, category.
    We aggregate by gap title as the skill identifier.
    """
    JobAnalysisGap = _get_model("matching", "JobAnalysisGap")
    if JobAnalysisGap is None:
        return {"trends": [], "total": 0, "most_common": []}

    gaps_qs = JobAnalysisGap.objects.filter(job_analysis__user=user)

    total = gaps_qs.count()
    if total == 0:
        return {"trends": [], "total": 0, "most_common": []}

    # Aggregate by gap title (used as skill name proxy)
    trend_rows = (
        gaps_qs.values("title")
        .annotate(
            gap_count=Count("id"),
            first_seen=Min("created_at"),
            last_seen=Max("created_at"),
        )
        .order_by("-gap_count")
    )

    trends = []
    skill_counts = []
    for row in trend_rows:
        severity_qs = gaps_qs.filter(title=row["title"]).values_list(
            "severity", flat=True
        )
        severities = list(severity_qs)
        avg_severity = _compute_average_severity(severities)

        trends.append({
            "skill_name": row["title"],
            "gap_count": row["gap_count"],
            "average_severity": avg_severity,
            "first_seen": row["first_seen"],
            "last_seen": row["last_seen"],
        })
        skill_counts.append((row["title"], row["gap_count"]))

    most_common = [name for name, _ in sorted(skill_counts, key=lambda x: -x[1])[:10]]

    return {"trends": trends, "total": total, "most_common": most_common}


def _compute_average_severity(severities):
    """Compute average severity from a list of severity strings."""
    severity_map = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    reverse_map = {1: "low", 2: "medium", 3: "high", 4: "critical"}

    numeric = [severity_map.get(s, 2) for s in severities if s]
    if not numeric:
        return "medium"
    avg = sum(numeric) / len(numeric)
    rounded = round(avg)
    return reverse_map.get(rounded, "medium")


# ---------------------------------------------------------------------------
# Resume insights queries
# ---------------------------------------------------------------------------


def get_resume_insights(user):
    """Get resume improvement metrics."""
    from apps.resumes.models import BaseResume

    base_count = BaseResume.objects.filter(
        user=user, archived_at__isnull=True
    ).count()

    ResumeVersion = _get_model("generation", "ResumeVersion")
    if ResumeVersion is None:
        return {
            "total_base_resumes": base_count,
            "total_versions": 0,
            "average_ats_score": None,
            "best_ats_score": None,
            "versions_per_job": 0.0,
            "most_tailored_sections": [],
        }

    versions_qs = ResumeVersion.objects.filter(user=user)
    total_versions = versions_qs.count()

    ats_stats = versions_qs.aggregate(
        average_ats=Avg("ats_score"),
        best_ats=Max("ats_score"),
    )

    # Compute versions per job posting
    jobs_with_versions = versions_qs.values("job_posting_id").distinct().count()
    versions_per_job = (
        round(total_versions / jobs_with_versions, 1) if jobs_with_versions > 0 else 0.0
    )

    # Determine most tailored sections from ResumeVersionSection
    most_tailored = _get_most_tailored_sections(versions_qs)

    return {
        "total_base_resumes": base_count,
        "total_versions": total_versions,
        "average_ats_score": (
            round(ats_stats["average_ats"]) if ats_stats["average_ats"] is not None else None
        ),
        "best_ats_score": (
            round(ats_stats["best_ats"]) if ats_stats["best_ats"] is not None else None
        ),
        "versions_per_job": versions_per_job,
        "most_tailored_sections": most_tailored,
    }


def _get_most_tailored_sections(versions_qs):
    """Determine which resume sections are most frequently tailored.

    Uses ResumeVersionSection.is_modified to count how often each
    section_type was modified across all resume versions.
    """
    ResumeVersionSection = _get_model("generation", "ResumeVersionSection")
    if ResumeVersionSection is None:
        return []

    try:
        rows = (
            ResumeVersionSection.objects.filter(
                resume_version__in=versions_qs,
                is_modified=True,
            )
            .values("section_type")
            .annotate(count=Count("id"))
            .order_by("-count")[:5]
        )
        return [row["section_type"] for row in rows]
    except Exception:
        logger.debug("Error computing most tailored sections")
        return []


# ---------------------------------------------------------------------------
# Pipeline stats queries
# ---------------------------------------------------------------------------


def get_pipeline_stats(user):
    """Get application pipeline statistics."""
    Application = _get_model("applications", "Application")
    if Application is None:
        return {
            "total_in_pipeline": 0,
            "conversion_rates": {},
            "average_time_in_stage": {},
            "weekly_applications": [],
        }

    apps_qs = Application.objects.filter(user=user)

    total_in_pipeline = apps_qs.exclude(
        status__in=["rejected", "withdrawn"],
    ).filter(is_archived=False).count()

    conversion_rates = _compute_conversion_rates(apps_qs)
    average_time_in_stage = _compute_average_time_in_stage(apps_qs)
    weekly_applications = _compute_weekly_applications(apps_qs)

    return {
        "total_in_pipeline": total_in_pipeline,
        "conversion_rates": conversion_rates,
        "average_time_in_stage": average_time_in_stage,
        "weekly_applications": weekly_applications,
    }


def _compute_conversion_rates(apps_qs):
    """Compute stage-to-stage conversion rates."""
    status_counts = dict(
        apps_qs.values("status").annotate(count=Count("id")).values_list("status", "count")
    )

    saved = status_counts.get("saved", 0)
    applied = status_counts.get("applied", 0)
    screening = status_counts.get("screening", 0)
    interviewing = status_counts.get("interviewing", 0)
    offer = status_counts.get("offer", 0)
    accepted = status_counts.get("accepted", 0)

    # Cumulative: everyone who reached a stage or beyond
    reached_applied = applied + screening + interviewing + offer + accepted
    reached_interview = interviewing + offer + accepted
    reached_offer = offer + accepted

    saved_to_applied = (
        round(reached_applied / (saved + reached_applied), 2)
        if (saved + reached_applied) > 0
        else 0.0
    )
    applied_to_interview = (
        round(reached_interview / (reached_applied or 1), 2)
        if reached_applied > 0
        else 0.0
    )
    interview_to_offer = (
        round(reached_offer / (reached_interview or 1), 2)
        if reached_interview > 0
        else 0.0
    )

    return {
        "saved_to_applied": saved_to_applied,
        "applied_to_interview": applied_to_interview,
        "interview_to_offer": interview_to_offer,
    }


def _compute_average_time_in_stage(apps_qs):
    """Compute average days spent in each pipeline stage using status history.

    ApplicationStatusHistory has: application, from_status, to_status, created_at.
    We pair consecutive transitions to compute duration in each stage.
    """
    ApplicationStatusHistory = _get_model("applications", "ApplicationStatusHistory")
    if ApplicationStatusHistory is None:
        return {}

    result = {}
    for from_status in ["saved", "applied", "interviewing"]:
        logs = ApplicationStatusHistory.objects.filter(
            application__in=apps_qs,
            from_status=from_status,
        )
        if not logs.exists():
            continue

        total_days = 0.0
        count = 0
        for log in logs:
            # Find when the application entered this status
            # by looking at the previous transition TO this status
            entered_log = (
                ApplicationStatusHistory.objects.filter(
                    application=log.application,
                    to_status=from_status,
                    created_at__lt=log.created_at,
                )
                .order_by("-created_at")
                .first()
            )

            if entered_log:
                entered_at = entered_log.created_at
            else:
                # First stage — use application created_at
                entered_at = log.application.created_at

            duration = (log.created_at - entered_at).total_seconds() / 86400
            if duration >= 0:
                total_days += duration
                count += 1

        if count > 0:
            result[from_status] = round(total_days / count, 1)

    return result


def _compute_weekly_applications(apps_qs, weeks=12):
    """Compute weekly application counts for the last N weeks."""
    now = timezone.now()
    result = []

    for i in range(weeks - 1, -1, -1):
        week_start = now - timedelta(weeks=i + 1)
        week_end = now - timedelta(weeks=i)
        count = apps_qs.filter(
            created_at__gte=week_start, created_at__lt=week_end
        ).count()
        iso_cal = week_start.isocalendar()
        week_label = f"{iso_cal[0]}-W{iso_cal[1]:02d}"
        result.append({"week": week_label, "count": count})

    return result
