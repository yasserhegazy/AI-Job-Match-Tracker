from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.jobs.api.serializers import (
    JobCreateTextSerializer,
    JobDetailSerializer,
    JobParseRunSerializer,
    JobRequirementSerializer,
    JobSkillSerializer,
    JobSummarySerializer,
    JobUpdateSerializer,
)
from apps.jobs.selectors.job_queries import (
    get_job_detail,
    get_job_requirements,
    get_job_skills,
    get_parse_runs,
    get_user_jobs,
)
from apps.jobs.services.create_job import create_job_from_text, create_job_from_url
from apps.jobs.services.manage_job import archive_job, update_job
from apps.jobs.services.parse_job import initiate_parse
from shared.utils.responses import (
    accepted_response,
    created_response,
    no_content_response,
    success_response,
)


class JobListCreateView(APIView):
    """GET /api/v1/jobs/ — List jobs; POST — Create job."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        status_filter = request.query_params.get("status", "active")
        search = request.query_params.get("q", "")
        page = request.query_params.get("page", 1)
        page_size = request.query_params.get("pageSize", 20)

        try:
            page = max(1, int(page))
            page_size = min(100, max(1, int(page_size)))
        except (ValueError, TypeError):
            page, page_size = 1, 20

        jobs = get_user_jobs(
            user=request.user,
            status_filter=status_filter,
            search=search,
        )

        # Manual pagination
        total = jobs.count()
        start = (page - 1) * page_size
        end = start + page_size
        page_jobs = jobs[start:end]

        serializer = JobSummarySerializer(page_jobs, many=True)
        return success_response({
            "results": serializer.data,
            "count": total,
            "page": page,
            "pageSize": page_size,
        })

    def post(self, request):
        serializer = JobCreateTextSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if data["source_type"] == "text":
            job = create_job_from_text(
                user=request.user,
                raw_content=data["raw_content"],
                title=data.get("title", ""),
                company_name=data.get("company_name", ""),
            )
            response_serializer = JobDetailSerializer(job)
            return created_response(response_serializer.data)
        else:
            job = create_job_from_url(
                user=request.user,
                source_url=data["source_url"],
                title=data.get("title", ""),
                company_name=data.get("company_name", ""),
            )
            response_serializer = JobSummarySerializer(job)
            return accepted_response(response_serializer.data)


class JobDetailView(APIView):
    """GET/PATCH/DELETE /api/v1/jobs/{jobId}/"""

    permission_classes = [IsAuthenticated]

    def _get_job(self, request, pk):
        job = get_job_detail(user=request.user, job_id=pk)
        if not job:
            raise NotFound("Job posting not found.")
        return job

    def get(self, request, pk):
        job = self._get_job(request, pk)
        serializer = JobDetailSerializer(job)
        return success_response(serializer.data)

    def patch(self, request, pk):
        job = self._get_job(request, pk)
        serializer = JobUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = update_job(job_posting=job, **serializer.validated_data)
        response_serializer = JobDetailSerializer(job)
        return success_response(response_serializer.data)

    def delete(self, request, pk):
        job = self._get_job(request, pk)
        archive_job(job_posting=job)
        return no_content_response()


class JobParseView(APIView):
    """POST /api/v1/jobs/{jobId}/parse/ — Trigger re-parse."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        job = get_job_detail(user=request.user, job_id=pk)
        if not job:
            raise NotFound("Job posting not found.")

        parse_run = initiate_parse(job_posting=job)
        serializer = JobParseRunSerializer(parse_run)
        return accepted_response(serializer.data)


class JobParseRunsView(APIView):
    """GET /api/v1/jobs/{jobId}/parse-runs/ — List parse attempts."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        job = get_job_detail(user=request.user, job_id=pk)
        if not job:
            raise NotFound("Job posting not found.")

        runs = get_parse_runs(job_posting=job)
        serializer = JobParseRunSerializer(runs, many=True)
        return success_response(serializer.data)


class JobRequirementsView(APIView):
    """GET /api/v1/jobs/{jobId}/requirements/ — List extracted requirements."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        job = get_job_detail(user=request.user, job_id=pk)
        if not job:
            raise NotFound("Job posting not found.")

        requirements = get_job_requirements(job_posting=job)
        serializer = JobRequirementSerializer(requirements, many=True)
        return success_response(serializer.data)


class JobSkillsView(APIView):
    """GET /api/v1/jobs/{jobId}/skills/ — List extracted skills."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        job = get_job_detail(user=request.user, job_id=pk)
        if not job:
            raise NotFound("Job posting not found.")

        skills = get_job_skills(job_posting=job)
        serializer = JobSkillSerializer(skills, many=True)
        return success_response(serializer.data)
