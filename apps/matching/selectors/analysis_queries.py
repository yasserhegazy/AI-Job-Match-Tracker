from django.db.models import QuerySet

from apps.matching.models import (
    JobAnalysis,
    JobAnalysisEvidence,
    JobAnalysisGap,
    JobAnalysisStrength,
)


def get_analysis(user, analysis_id) -> JobAnalysis | None:
    """Get an analysis by ID, scoped to the requesting user."""
    try:
        return (
            JobAnalysis.objects
            .select_related("job_posting", "base_resume")
            .prefetch_related("score_components", "runs")
            .get(pk=analysis_id, user=user)
        )
    except JobAnalysis.DoesNotExist:
        return None


def get_user_analyses(user) -> QuerySet[JobAnalysis]:
    """Get all analyses for a user, ordered by newest first."""
    return (
        JobAnalysis.objects
        .filter(user=user)
        .select_related("job_posting", "base_resume")
        .order_by("-created_at")
    )


def get_evidence(analysis: JobAnalysis) -> QuerySet[JobAnalysisEvidence]:
    """Get all evidence records for an analysis."""
    return analysis.evidence.all()


def get_gaps(analysis: JobAnalysis) -> QuerySet[JobAnalysisGap]:
    """Get all gap records for an analysis."""
    return analysis.gaps.all()


def get_strengths(analysis: JobAnalysis) -> QuerySet[JobAnalysisStrength]:
    """Get all strength records for an analysis."""
    return analysis.strengths.all()
