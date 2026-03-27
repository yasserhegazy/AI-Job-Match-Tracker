from django.urls import path

from apps.resumes.api.views import (
    ParseRunConfirmView,
    ParseRunDetailView,
    ResumeDefaultView,
    ResumeDetailView,
    ResumeListCreateView,
    ResumeParseRunsView,
    ResumeParseView,
)

urlpatterns = [
    path("resumes", ResumeListCreateView.as_view(), name="resume-list-create"),
    path("resumes/<uuid:pk>", ResumeDetailView.as_view(), name="resume-detail"),
    path("resumes/<uuid:pk>/set-default", ResumeDefaultView.as_view(), name="resume-set-default"),
    # Parse endpoints
    path("resumes/<uuid:pk>/parse", ResumeParseView.as_view(), name="resume-parse"),
    path("resumes/<uuid:pk>/parse-runs", ResumeParseRunsView.as_view(), name="resume-parse-runs"),
    path(
        "resumes/<uuid:pk>/parse-runs/<uuid:parse_run_id>",
        ParseRunDetailView.as_view(),
        name="parse-run-detail",
    ),
    path(
        "resumes/<uuid:pk>/parse-runs/<uuid:parse_run_id>/confirm",
        ParseRunConfirmView.as_view(),
        name="parse-run-confirm",
    ),
]
