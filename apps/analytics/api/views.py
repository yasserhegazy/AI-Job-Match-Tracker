import logging

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.analytics.api.serializers import (
    DashboardOverviewSerializer,
    PipelineStatsSerializer,
    ResumeInsightsSerializer,
    SkillGapTrendsSerializer,
)
from apps.analytics.services.dashboard_service import get_dashboard_overview
from apps.analytics.services.pipeline_service import get_pipeline_stats
from apps.analytics.services.resume_insights_service import get_resume_insights
from apps.analytics.services.skill_gap_service import get_skill_gap_trends
from shared.utils.responses import success_response

logger = logging.getLogger(__name__)


class DashboardOverviewView(APIView):
    """GET /api/v1/dashboard/overview — Main dashboard metrics."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = get_dashboard_overview(request.user)
        serializer = DashboardOverviewSerializer(data)
        return success_response(serializer.data)


class SkillGapTrendsView(APIView):
    """GET /api/v1/dashboard/skill-gap-trends — Skill gap trends over time."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = get_skill_gap_trends(request.user)
        serializer = SkillGapTrendsSerializer(data)
        return success_response(serializer.data)


class ResumeInsightsView(APIView):
    """GET /api/v1/dashboard/resume-insights — Resume improvement metrics."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = get_resume_insights(request.user)
        serializer = ResumeInsightsSerializer(data)
        return success_response(serializer.data)


class PipelineStatsView(APIView):
    """GET /api/v1/dashboard/pipeline-stats — Application pipeline statistics."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = get_pipeline_stats(request.user)
        serializer = PipelineStatsSerializer(data)
        return success_response(serializer.data)
