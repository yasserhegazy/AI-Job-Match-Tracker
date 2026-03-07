from rest_framework.exceptions import NotFound
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.resumes.api.serializers import (
    ResumeDetailSerializer,
    ResumeSummarySerializer,
    ResumeUpdateSerializer,
    ResumeUploadSerializer,
)
from apps.resumes.selectors.resume_queries import get_resume_by_id, get_user_resumes
from apps.resumes.services.archive_resume import archive_resume
from apps.resumes.services.select_default_resume import set_default_resume
from apps.resumes.services.update_resume import update_resume_metadata
from apps.resumes.services.upload_resume import upload_resume
from shared.utils.responses import created_response, no_content_response, success_response


class ResumeListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def get(self, request):
        include_archived = request.query_params.get("archived", "false").lower() == "true"
        resumes = get_user_resumes(request.user, include_archived=include_archived)
        serializer = ResumeSummarySerializer(resumes, many=True)
        return success_response(serializer.data)

    def post(self, request):
        serializer = ResumeUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resume = upload_resume(
            user=request.user,
            file=serializer.validated_data["file"],
            title=serializer.validated_data.get("title", ""),
        )
        response_serializer = ResumeSummarySerializer(resume)
        return created_response(response_serializer.data)


class ResumeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_resume(self, request, pk):
        resume = get_resume_by_id(request.user, pk)
        if not resume:
            raise NotFound("Resume not found.")
        return resume

    def get(self, request, pk):
        resume = self._get_resume(request, pk)
        serializer = ResumeDetailSerializer(resume)
        return success_response(serializer.data)

    def patch(self, request, pk):
        resume = self._get_resume(request, pk)
        serializer = ResumeUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated = serializer.validated_data
        if "isDefault" in validated and validated["isDefault"]:
            resume = set_default_resume(request.user, pk)

        update_fields = {}
        if "title" in validated:
            update_fields["title"] = validated["title"]

        if update_fields:
            resume = update_resume_metadata(resume, update_fields)

        response_serializer = ResumeDetailSerializer(resume)
        return success_response(response_serializer.data)

    def delete(self, request, pk):
        resume = self._get_resume(request, pk)
        archive_resume(resume)
        return no_content_response()


class ResumeDefaultView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        resume = set_default_resume(request.user, pk)
        serializer = ResumeSummarySerializer(resume)
        return success_response(serializer.data)
