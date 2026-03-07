from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.profiles.api.serializers import (
    EducationSerializer,
    ExperienceSerializer,
    ProfileResponseSerializer,
    ProfileSkillReadSerializer,
    ProfileSkillsInputSerializer,
    ProfileUpdateSerializer,
    ProjectSerializer,
    SkillSerializer,
    TargetRoleSerializer,
    TargetRolesInputSerializer,
)
from apps.profiles.selectors.profile_queries import (
    get_education,
    get_experiences,
    get_profile_skills,
    get_profile_with_sections,
    get_projects,
    get_target_roles,
    search_skills,
)
from apps.profiles.services.create_profile import create_profile, update_profile
from apps.profiles.services.manage_profile_sections import (
    create_education,
    create_experience,
    create_project,
    delete_education,
    delete_experience,
    delete_project,
    set_profile_skills,
    update_education,
    update_experience,
    update_project,
)
from apps.profiles.services.manage_target_roles import (
    add_target_role,
    delete_target_role,
    set_target_roles,
)
from shared.utils.responses import created_response, no_content_response, success_response


class ProfileMeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        serializer = ProfileResponseSerializer(profile)
        return success_response(serializer.data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)

        # Map camelCase to snake_case
        field_map = {
            "fullName": "full_name",
            "headline": "headline",
            "summary": "summary",
            "locationText": "location_text",
            "countryCode": "country_code",
            "yearsOfExperience": "years_of_experience",
            "workModePreference": "work_mode_preference",
            "linkedinUrl": "linkedin_url",
            "githubUrl": "github_url",
            "portfolioUrl": "portfolio_url",
        }
        update_data = {}
        for camel, snake in field_map.items():
            if camel in serializer.validated_data:
                update_data[snake] = serializer.validated_data[camel]

        profile = update_profile(profile, update_data)
        response_serializer = ProfileResponseSerializer(profile)
        return success_response(response_serializer.data)


class TargetRolesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        roles = get_target_roles(profile)
        serializer = TargetRoleSerializer(roles, many=True)
        return success_response(serializer.data)

    def post(self, request):
        serializer = TargetRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        role = add_target_role(
            profile,
            role_name=serializer.validated_data["role_name"],
            priority=serializer.validated_data.get("priority"),
        )
        response_serializer = TargetRoleSerializer(role)
        return created_response(response_serializer.data)

    def put(self, request):
        serializer = TargetRolesInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)

        roles_data = [
            {"role_name": r["role_name"], "priority": r.get("priority", i + 1)}
            for i, r in enumerate(serializer.validated_data["roles"])
        ]
        roles = set_target_roles(profile, roles_data)
        response_serializer = TargetRoleSerializer(roles, many=True)
        return success_response(response_serializer.data)


class TargetRoleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        delete_target_role(profile, pk)
        return no_content_response()


class ProfileSkillsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        skills = get_profile_skills(profile)
        serializer = ProfileSkillReadSerializer(skills, many=True)
        return success_response(serializer.data)

    def put(self, request):
        serializer = ProfileSkillsInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)

        skills_data = [
            {
                "skill_id": s.get("skillId"),
                "skill_name": s.get("skillName", ""),
                "proficiency_level": s.get("proficiencyLevel", ""),
                "years_used": s.get("yearsUsed"),
                "is_primary": s.get("isPrimary", False),
            }
            for s in serializer.validated_data["skills"]
        ]
        profile_skills = set_profile_skills(profile, skills_data)
        response_serializer = ProfileSkillReadSerializer(profile_skills, many=True)
        return success_response(response_serializer.data)


class SkillSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = request.query_params.get("search", "")
        category = request.query_params.get("category", "")
        try:
            limit = min(int(request.query_params.get("limit", 20)), 50)
        except (ValueError, TypeError):
            limit = 20
        skills = search_skills(query=query, category=category, limit=limit)
        serializer = SkillSerializer(skills, many=True)
        return success_response(serializer.data)


# --- Experience CRUD ---


class ExperienceListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        experiences = get_experiences(profile)
        serializer = ExperienceSerializer(experiences, many=True)
        return success_response(serializer.data)

    def post(self, request):
        serializer = ExperienceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        experience = create_experience(profile, serializer.validated_data)
        response_serializer = ExperienceSerializer(experience)
        return created_response(response_serializer.data)


class ExperienceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_experience(self, request, pk):
        from apps.profiles.models import ProfileExperience

        try:
            exp = ProfileExperience.objects.select_related("profile__user").get(pk=pk)
        except ProfileExperience.DoesNotExist:
            from rest_framework.exceptions import NotFound

            raise NotFound("Experience not found.") from None
        if exp.profile.user != request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("You do not own this resource.")
        return exp

    def patch(self, request, pk):
        experience = self._get_experience(request, pk)
        serializer = ExperienceSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        experience = update_experience(experience, serializer.validated_data)
        response_serializer = ExperienceSerializer(experience)
        return success_response(response_serializer.data)

    def delete(self, request, pk):
        experience = self._get_experience(request, pk)
        delete_experience(experience)
        return no_content_response()


# --- Education CRUD ---


class EducationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        education = get_education(profile)
        serializer = EducationSerializer(education, many=True)
        return success_response(serializer.data)

    def post(self, request):
        serializer = EducationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        edu = create_education(profile, serializer.validated_data)
        response_serializer = EducationSerializer(edu)
        return created_response(response_serializer.data)


class EducationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_education(self, request, pk):
        from apps.profiles.models import ProfileEducation

        try:
            edu = ProfileEducation.objects.select_related("profile__user").get(pk=pk)
        except ProfileEducation.DoesNotExist:
            from rest_framework.exceptions import NotFound

            raise NotFound("Education not found.") from None
        if edu.profile.user != request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("You do not own this resource.")
        return edu

    def patch(self, request, pk):
        education = self._get_education(request, pk)
        serializer = EducationSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        education = update_education(education, serializer.validated_data)
        response_serializer = EducationSerializer(education)
        return success_response(response_serializer.data)

    def delete(self, request, pk):
        education = self._get_education(request, pk)
        delete_education(education)
        return no_content_response()


# --- Project CRUD ---


class ProjectListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        projects = get_projects(profile)
        serializer = ProjectSerializer(projects, many=True)
        return success_response(serializer.data)

    def post(self, request):
        serializer = ProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = get_profile_with_sections(request.user)
        if not profile:
            profile = create_profile(request.user)
        project = create_project(profile, serializer.validated_data)
        response_serializer = ProjectSerializer(project)
        return created_response(response_serializer.data)


class ProjectDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_project(self, request, pk):
        from apps.profiles.models import ProfileProject

        try:
            proj = ProfileProject.objects.select_related("profile__user").get(pk=pk)
        except ProfileProject.DoesNotExist:
            from rest_framework.exceptions import NotFound

            raise NotFound("Project not found.") from None
        if proj.profile.user != request.user:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("You do not own this resource.")
        return proj

    def patch(self, request, pk):
        project = self._get_project(request, pk)
        serializer = ProjectSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        project = update_project(project, serializer.validated_data)
        response_serializer = ProjectSerializer(project)
        return success_response(response_serializer.data)

    def delete(self, request, pk):
        project = self._get_project(request, pk)
        delete_project(project)
        return no_content_response()
