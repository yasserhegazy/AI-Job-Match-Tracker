from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.generation.api.serializers import (
    CoverLetterDetailSerializer,
    CoverLetterSummarySerializer,
    CreateCoverLetterSerializer,
    CreateResumeVersionSerializer,
    ResumeVersionDetailSerializer,
    ResumeVersionSectionSerializer,
    ResumeVersionSummarySerializer,
    UpdateCoverLetterSerializer,
    UpdateResumeVersionSerializer,
    UpdateSectionSerializer,
)
from apps.generation.selectors.generation_queries import (
    get_cover_letter_detail,
    get_cover_letters,
    get_resume_versions,
    get_section_by_id,
    get_sections,
    get_version_detail,
)
from apps.generation.services.generate_cover_letter import (
    initiate_cover_letter_generation,
)
from apps.generation.services.generate_resume import initiate_resume_generation
from apps.generation.services.manage_versions import (
    delete_cover_letter,
    update_cover_letter_content,
    update_section_content,
    update_version_label,
)
from shared.utils.responses import (
    accepted_response,
    no_content_response,
    success_response,
)


# ---------------------------------------------------------------------------
# Resume Version views
# ---------------------------------------------------------------------------


class ResumeVersionListView(APIView):
    """GET /api/v1/resume-versions/ — List user's resume versions."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        versions = get_resume_versions(request.user)
        serializer = ResumeVersionSummarySerializer(versions, many=True)
        return success_response(serializer.data)


class JobResumeVersionCreateView(APIView):
    """POST /api/v1/jobs/{jobId}/resume-versions — Generate tailored resume."""

    permission_classes = [IsAuthenticated]

    def post(self, request, job_id):
        serializer = CreateResumeVersionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        version = initiate_resume_generation(
            user=request.user,
            job_posting_id=job_id,
            base_resume_id=serializer.validated_data["baseResumeId"],
        )
        response_serializer = ResumeVersionSummarySerializer(version)
        return accepted_response(response_serializer.data)


class ResumeVersionDetailView(APIView):
    """GET/PATCH /api/v1/resume-versions/{versionId}."""

    permission_classes = [IsAuthenticated]

    def _get_version(self, request, version_id):
        version = get_version_detail(request.user, version_id)
        if not version:
            raise NotFound("Resume version not found.")
        return version

    def get(self, request, version_id):
        version = self._get_version(request, version_id)
        serializer = ResumeVersionDetailSerializer(version)
        return success_response(serializer.data)

    def patch(self, request, version_id):
        version = self._get_version(request, version_id)
        serializer = UpdateResumeVersionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if "versionLabel" in serializer.validated_data:
            version = update_version_label(
                version, serializer.validated_data["versionLabel"]
            )

        response_serializer = ResumeVersionDetailSerializer(version)
        return success_response(response_serializer.data)


class ResumeVersionSectionsView(APIView):
    """GET /api/v1/resume-versions/{versionId}/sections."""

    permission_classes = [IsAuthenticated]

    def get(self, request, version_id):
        version = get_version_detail(request.user, version_id)
        if not version:
            raise NotFound("Resume version not found.")

        sections = get_sections(version)
        serializer = ResumeVersionSectionSerializer(sections, many=True)
        return success_response(serializer.data)


class ResumeVersionSectionDetailView(APIView):
    """PATCH /api/v1/resume-versions/{versionId}/sections/{sectionId}."""

    permission_classes = [IsAuthenticated]

    def patch(self, request, version_id, section_id):
        version = get_version_detail(request.user, version_id)
        if not version:
            raise NotFound("Resume version not found.")

        section = get_section_by_id(version, section_id)
        if not section:
            raise NotFound("Section not found.")

        serializer = UpdateSectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        section = update_section_content(
            section, serializer.validated_data["tailoredContent"]
        )
        response_serializer = ResumeVersionSectionSerializer(section)
        return success_response(response_serializer.data)


# ---------------------------------------------------------------------------
# Cover Letter views
# ---------------------------------------------------------------------------


class CoverLetterListView(APIView):
    """GET /api/v1/cover-letters/ — List user's cover letters."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        letters = get_cover_letters(request.user)
        serializer = CoverLetterSummarySerializer(letters, many=True)
        return success_response(serializer.data)


class JobCoverLetterCreateView(APIView):
    """POST /api/v1/jobs/{jobId}/cover-letters — Generate cover letter."""

    permission_classes = [IsAuthenticated]

    def post(self, request, job_id):
        serializer = CreateCoverLetterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        letter = initiate_cover_letter_generation(
            user=request.user,
            job_posting_id=job_id,
            tone=serializer.validated_data.get("tone", "professional"),
            job_analysis_id=serializer.validated_data.get("analysisId"),
        )
        response_serializer = CoverLetterSummarySerializer(letter)
        return accepted_response(response_serializer.data)


class CoverLetterDetailView(APIView):
    """GET/PATCH/DELETE /api/v1/cover-letters/{letterId}."""

    permission_classes = [IsAuthenticated]

    def _get_letter(self, request, letter_id):
        letter = get_cover_letter_detail(request.user, letter_id)
        if not letter:
            raise NotFound("Cover letter not found.")
        return letter

    def get(self, request, letter_id):
        letter = self._get_letter(request, letter_id)
        serializer = CoverLetterDetailSerializer(letter)
        return success_response(serializer.data)

    def patch(self, request, letter_id):
        letter = self._get_letter(request, letter_id)
        serializer = UpdateCoverLetterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        letter = update_cover_letter_content(
            letter, serializer.validated_data
        )
        response_serializer = CoverLetterDetailSerializer(letter)
        return success_response(response_serializer.data)

    def delete(self, request, letter_id):
        letter = self._get_letter(request, letter_id)
        delete_cover_letter(letter)
        return no_content_response()
