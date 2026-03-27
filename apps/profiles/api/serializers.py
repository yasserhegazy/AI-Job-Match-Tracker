from rest_framework import serializers

from apps.profiles.models import (
    CandidateProfile,
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    ProfileTargetRole,
    Skill,
)

# --- Skill ---


class SkillSerializer(serializers.ModelSerializer):
    displayName = serializers.CharField(source="display_name")

    class Meta:
        model = Skill
        fields = ["id", "slug", "displayName", "category"]
        read_only_fields = fields


# --- Target Roles ---


class TargetRoleSerializer(serializers.ModelSerializer):
    roleName = serializers.CharField(source="role_name")

    class Meta:
        model = ProfileTargetRole
        fields = ["id", "roleName", "priority"]
        read_only_fields = ["id"]


class TargetRolesInputSerializer(serializers.Serializer):
    roles = TargetRoleSerializer(many=True)


# --- Profile Skills ---


class ProfileSkillReadSerializer(serializers.ModelSerializer):
    skillId = serializers.UUIDField(source="skill.id", read_only=True)
    skillName = serializers.CharField(source="skill.display_name", read_only=True)
    skillSlug = serializers.CharField(source="skill.slug", read_only=True)
    skillCategory = serializers.CharField(source="skill.category", read_only=True)
    proficiencyLevel = serializers.CharField(source="proficiency_level")
    yearsUsed = serializers.DecimalField(source="years_used", max_digits=4, decimal_places=1, allow_null=True)
    isPrimary = serializers.BooleanField(source="is_primary")

    class Meta:
        model = ProfileSkill
        fields = [
            "id",
            "skillId",
            "skillName",
            "skillSlug",
            "skillCategory",
            "proficiencyLevel",
            "yearsUsed",
            "source",
            "isPrimary",
        ]
        read_only_fields = fields


class ProfileSkillInputItemSerializer(serializers.Serializer):
    skillId = serializers.UUIDField(required=False, allow_null=True)
    skillName = serializers.CharField(required=False, allow_blank=True)
    proficiencyLevel = serializers.CharField(required=False, allow_blank=True, default="")
    yearsUsed = serializers.DecimalField(max_digits=4, decimal_places=1, required=False, allow_null=True, default=None)
    isPrimary = serializers.BooleanField(required=False, default=False)


class ProfileSkillsInputSerializer(serializers.Serializer):
    skills = ProfileSkillInputItemSerializer(many=True)


# --- Profile Basics ---


class ProfileUpdateSerializer(serializers.Serializer):
    fullName = serializers.CharField(max_length=255, required=False)
    headline = serializers.CharField(max_length=255, required=False, allow_blank=True)
    summary = serializers.CharField(required=False, allow_blank=True)
    locationText = serializers.CharField(max_length=255, required=False, allow_blank=True)
    countryCode = serializers.CharField(max_length=10, required=False, allow_blank=True)
    yearsOfExperience = serializers.DecimalField(max_digits=4, decimal_places=1, required=False, allow_null=True)
    workModePreference = serializers.CharField(max_length=30, required=False, allow_blank=True)
    linkedinUrl = serializers.URLField(required=False, allow_blank=True)
    githubUrl = serializers.URLField(required=False, allow_blank=True)
    portfolioUrl = serializers.URLField(required=False, allow_blank=True)


class ProfileResponseSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name")
    headline = serializers.CharField()
    summary = serializers.CharField()
    locationText = serializers.CharField(source="location_text")
    countryCode = serializers.CharField(source="country_code")
    yearsOfExperience = serializers.DecimalField(source="years_of_experience", max_digits=4, decimal_places=1)
    workModePreference = serializers.CharField(source="work_mode_preference")
    linkedinUrl = serializers.URLField(source="linkedin_url")
    githubUrl = serializers.URLField(source="github_url")
    portfolioUrl = serializers.URLField(source="portfolio_url")
    targetRoles = TargetRoleSerializer(source="target_roles", many=True, read_only=True)
    skills = ProfileSkillReadSerializer(many=True, read_only=True)
    completionStatus = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = CandidateProfile
        fields = [
            "id",
            "fullName",
            "headline",
            "summary",
            "locationText",
            "countryCode",
            "yearsOfExperience",
            "workModePreference",
            "linkedinUrl",
            "githubUrl",
            "portfolioUrl",
            "targetRoles",
            "skills",
            "completionStatus",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = [
            "id",
            "targetRoles",
            "skills",
            "completionStatus",
            "createdAt",
            "updatedAt",
        ]

    def get_completionStatus(self, obj):
        from apps.profiles.selectors.profile_queries import get_profile_completion_status

        return get_profile_completion_status(obj)


# --- Experiences ---


class ExperienceSerializer(serializers.ModelSerializer):
    companyName = serializers.CharField(source="company_name")
    employmentType = serializers.CharField(source="employment_type", required=False, allow_blank=True)
    locationText = serializers.CharField(source="location_text", required=False, allow_blank=True)
    startDate = serializers.DateField(source="start_date", required=False, allow_null=True)
    endDate = serializers.DateField(source="end_date", required=False, allow_null=True)
    isCurrent = serializers.BooleanField(source="is_current", required=False, default=False)
    sortOrder = serializers.IntegerField(source="sort_order", required=False, default=0)

    class Meta:
        model = ProfileExperience
        fields = [
            "id",
            "companyName",
            "title",
            "employmentType",
            "locationText",
            "startDate",
            "endDate",
            "isCurrent",
            "description",
            "sortOrder",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = ["id", "createdAt", "updatedAt"]

    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)


# --- Education ---


class EducationSerializer(serializers.ModelSerializer):
    institutionName = serializers.CharField(source="institution_name")
    degreeName = serializers.CharField(source="degree_name", required=False, allow_blank=True)
    fieldOfStudy = serializers.CharField(source="field_of_study", required=False, allow_blank=True)
    startDate = serializers.DateField(source="start_date", required=False, allow_null=True)
    endDate = serializers.DateField(source="end_date", required=False, allow_null=True)
    gradeText = serializers.CharField(source="grade_text", required=False, allow_blank=True)
    sortOrder = serializers.IntegerField(source="sort_order", required=False, default=0)

    class Meta:
        model = ProfileEducation
        fields = [
            "id",
            "institutionName",
            "degreeName",
            "fieldOfStudy",
            "startDate",
            "endDate",
            "gradeText",
            "description",
            "sortOrder",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = ["id", "createdAt", "updatedAt"]

    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)


# --- Projects ---


class ProjectSerializer(serializers.ModelSerializer):
    repoUrl = serializers.URLField(source="repo_url", required=False, allow_blank=True)
    demoUrl = serializers.URLField(source="demo_url", required=False, allow_blank=True)
    startDate = serializers.DateField(source="start_date", required=False, allow_null=True)
    endDate = serializers.DateField(source="end_date", required=False, allow_null=True)
    sortOrder = serializers.IntegerField(source="sort_order", required=False, default=0)

    class Meta:
        model = ProfileProject
        fields = [
            "id",
            "name",
            "description",
            "repoUrl",
            "demoUrl",
            "startDate",
            "endDate",
            "sortOrder",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = ["id", "createdAt", "updatedAt"]

    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)
