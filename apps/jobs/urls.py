from django.urls import path

from apps.jobs.api.views import (
    JobDetailView,
    JobListCreateView,
    JobParseRunsView,
    JobParseView,
    JobRequirementsView,
    JobSkillsView,
)

urlpatterns = [
    path("jobs/", JobListCreateView.as_view(), name="job-list-create"),
    path("jobs/<uuid:pk>/", JobDetailView.as_view(), name="job-detail"),
    path("jobs/<uuid:pk>/parse/", JobParseView.as_view(), name="job-parse"),
    path("jobs/<uuid:pk>/parse-runs/", JobParseRunsView.as_view(), name="job-parse-runs"),
    path("jobs/<uuid:pk>/requirements/", JobRequirementsView.as_view(), name="job-requirements"),
    path("jobs/<uuid:pk>/skills/", JobSkillsView.as_view(), name="job-skills"),
]
