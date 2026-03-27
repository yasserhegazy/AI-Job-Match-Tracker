from django.urls import path

from apps.analytics.api.views import (
    DashboardOverviewView,
    PipelineStatsView,
    ResumeInsightsView,
    SkillGapTrendsView,
)

urlpatterns = [
    path("dashboard/overview", DashboardOverviewView.as_view(), name="dashboard-overview"),
    path("dashboard/skill-gap-trends", SkillGapTrendsView.as_view(), name="dashboard-skill-gap-trends"),
    path("dashboard/resume-insights", ResumeInsightsView.as_view(), name="dashboard-resume-insights"),
    path("dashboard/pipeline-stats", PipelineStatsView.as_view(), name="dashboard-pipeline-stats"),
]
