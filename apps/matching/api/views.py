import logging

from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.jobs.models import JobPosting
from apps.matching.api.serializers import (
    AnalysisDetailSerializer,
    AnalysisSummarySerializer,
    EvidenceSerializer,
    GapSerializer,
    RunAnalysisRequestSerializer,
    StrengthSerializer,
)
from apps.matching.selectors.analysis_queries import (
    get_analysis,
    get_evidence,
    get_gaps,
    get_strengths,
    get_user_analyses,
)
from apps.matching.services.run_analysis import initiate_analysis
from shared.utils.responses import accepted_response, success_response

logger = logging.getLogger(__name__)


class JobAnalysisCreateView(APIView):
    """POST /api/v1/jobs/{jobId}/analysis — Trigger async analysis."""

    permission_classes = [IsAuthenticated]

    def post(self, request, job_id):
        serializer = RunAnalysisRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            job_posting = JobPosting.objects.get(pk=job_id, user=request.user)
        except JobPosting.DoesNotExist:
            raise NotFound("Job posting not found.")

        analysis = initiate_analysis(
            job_posting=job_posting,
            base_resume_id=serializer.validated_data["baseResumeId"],
            user=request.user,
            force_regenerate=serializer.validated_data["forceRegenerate"],
        )

        response_serializer = AnalysisSummarySerializer(analysis)
        return accepted_response(response_serializer.data)


class AnalysisDetailView(APIView):
    """GET /api/v1/analyses/{analysisId} — Full analysis with scores."""

    permission_classes = [IsAuthenticated]

    def get(self, request, analysis_id):
        analysis = get_analysis(request.user, analysis_id)
        if not analysis:
            raise NotFound("Analysis not found.")

        serializer = AnalysisDetailSerializer(analysis)
        return success_response(serializer.data)


class AnalysisListView(APIView):
    """GET /api/v1/analyses/ — List user's analyses (paginated)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        analyses = get_user_analyses(request.user)
        serializer = AnalysisSummarySerializer(analyses, many=True)
        return success_response(serializer.data)


class AnalysisEvidenceView(APIView):
    """GET /api/v1/analyses/{analysisId}/evidence — Evidence list."""

    permission_classes = [IsAuthenticated]

    def get(self, request, analysis_id):
        analysis = get_analysis(request.user, analysis_id)
        if not analysis:
            raise NotFound("Analysis not found.")

        evidence = get_evidence(analysis)
        serializer = EvidenceSerializer(evidence, many=True)
        return success_response(serializer.data)


class AnalysisGapsView(APIView):
    """GET /api/v1/analyses/{analysisId}/gaps — Gaps list."""

    permission_classes = [IsAuthenticated]

    def get(self, request, analysis_id):
        analysis = get_analysis(request.user, analysis_id)
        if not analysis:
            raise NotFound("Analysis not found.")

        gaps = get_gaps(analysis)
        serializer = GapSerializer(gaps, many=True)
        return success_response(serializer.data)


class AnalysisStrengthsView(APIView):
    """GET /api/v1/analyses/{analysisId}/strengths — Strengths list."""

    permission_classes = [IsAuthenticated]

    def get(self, request, analysis_id):
        analysis = get_analysis(request.user, analysis_id)
        if not analysis:
            raise NotFound("Analysis not found.")

        strengths = get_strengths(analysis)
        serializer = StrengthSerializer(strengths, many=True)
        return success_response(serializer.data)
