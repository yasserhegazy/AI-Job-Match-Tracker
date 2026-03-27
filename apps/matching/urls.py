from django.urls import path

from apps.matching.api.views import (
    AnalysisDetailView,
    AnalysisEvidenceView,
    AnalysisGapsView,
    AnalysisListView,
    AnalysisStrengthsView,
    JobAnalysisCreateView,
)

urlpatterns = [
    # Trigger analysis on a job posting
    path(
        "jobs/<uuid:job_id>/analysis",
        JobAnalysisCreateView.as_view(),
        name="job-analysis-create",
    ),
    # Analysis CRUD
    path(
        "analyses",
        AnalysisListView.as_view(),
        name="analysis-list",
    ),
    path(
        "analyses/<uuid:analysis_id>",
        AnalysisDetailView.as_view(),
        name="analysis-detail",
    ),
    path(
        "analyses/<uuid:analysis_id>/evidence",
        AnalysisEvidenceView.as_view(),
        name="analysis-evidence",
    ),
    path(
        "analyses/<uuid:analysis_id>/gaps",
        AnalysisGapsView.as_view(),
        name="analysis-gaps",
    ),
    path(
        "analyses/<uuid:analysis_id>/strengths",
        AnalysisStrengthsView.as_view(),
        name="analysis-strengths",
    ),
]
