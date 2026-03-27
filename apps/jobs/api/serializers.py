from rest_framework import serializers

from apps.jobs.models import JobKeyword, JobParseRun, JobPosting, JobRequirement, JobSkill


# --- Request Serializers ---


class JobCreateTextSerializer(serializers.Serializer):
    """Request body for creating a job from pasted text."""

    sourceType = serializers.ChoiceField(choices=["text", "url"], source="source_type")
    rawContent = serializers.CharField(required=False, allow_blank=True, source="raw_content", default="")
    sourceUrl = serializers.URLField(required=False, allow_blank=True, source="source_url", default="")
    title = serializers.CharField(max_length=255, required=False, default="")
    companyName = serializers.CharField(max_length=255, required=False, default="", source="company_name")

    def validate(self, attrs):
        source_type = attrs.get("source_type")
        if source_type == "text" and not attrs.get("raw_content", "").strip():
            raise serializers.ValidationError({"rawContent": "Raw content is required for text source."})
        if source_type == "url" and not attrs.get("source_url", "").strip():
            raise serializers.ValidationError({"sourceUrl": "Source URL is required for URL source."})
        return attrs


class JobUpdateSerializer(serializers.Serializer):
    """Request body for updating job metadata."""

    title = serializers.CharField(max_length=255, required=False)
    companyName = serializers.CharField(max_length=255, required=False, source="company_name")
    locationText = serializers.CharField(max_length=255, required=False, source="location_text")
    workModel = serializers.CharField(max_length=50, required=False, source="work_model")
    employmentType = serializers.CharField(max_length=50, required=False, source="employment_type")
    experienceLevel = serializers.CharField(max_length=50, required=False, source="experience_level")
    salaryMin = serializers.IntegerField(required=False, allow_null=True, source="salary_min")
    salaryMax = serializers.IntegerField(required=False, allow_null=True, source="salary_max")
    salaryCurrency = serializers.CharField(max_length=10, required=False, source="salary_currency")


# --- Response Serializers ---


class JobSummarySerializer(serializers.ModelSerializer):
    """Lightweight serializer for job listings."""

    sourceType = serializers.CharField(source="source_type")
    companyName = serializers.CharField(source="company_name")
    locationText = serializers.CharField(source="location_text")
    workModel = serializers.CharField(source="work_model")
    employmentType = serializers.CharField(source="employment_type")
    experienceLevel = serializers.CharField(source="experience_level")
    parsingStatus = serializers.CharField(source="parsing_status")
    isArchived = serializers.BooleanField(source="is_archived")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = JobPosting
        fields = [
            "id",
            "title",
            "companyName",
            "locationText",
            "workModel",
            "employmentType",
            "experienceLevel",
            "sourceType",
            "parsingStatus",
            "isArchived",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class JobDetailSerializer(serializers.ModelSerializer):
    """Full serializer for job detail."""

    sourceType = serializers.CharField(source="source_type")
    sourceUrl = serializers.CharField(source="source_url")
    rawContent = serializers.CharField(source="raw_content")
    companyName = serializers.CharField(source="company_name")
    locationText = serializers.CharField(source="location_text")
    workModel = serializers.CharField(source="work_model")
    employmentType = serializers.CharField(source="employment_type")
    experienceLevel = serializers.CharField(source="experience_level")
    salaryMin = serializers.IntegerField(source="salary_min")
    salaryMax = serializers.IntegerField(source="salary_max")
    salaryCurrency = serializers.CharField(source="salary_currency")
    descriptionClean = serializers.CharField(source="description_clean")
    parsingStatus = serializers.CharField(source="parsing_status")
    isArchived = serializers.BooleanField(source="is_archived")
    postedAt = serializers.DateTimeField(source="posted_at")
    expiresAt = serializers.DateTimeField(source="expires_at")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = JobPosting
        fields = [
            "id",
            "title",
            "sourceType",
            "sourceUrl",
            "rawContent",
            "companyName",
            "locationText",
            "workModel",
            "employmentType",
            "experienceLevel",
            "salaryMin",
            "salaryMax",
            "salaryCurrency",
            "descriptionClean",
            "parsingStatus",
            "isArchived",
            "postedAt",
            "expiresAt",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class JobParseRunSerializer(serializers.ModelSerializer):
    """Serializer for parse run listings."""

    jobPostingId = serializers.UUIDField(source="job_posting_id")
    parserName = serializers.CharField(source="parser_name")
    parserVersion = serializers.CharField(source="parser_version")
    rawOutput = serializers.JSONField(source="raw_output")
    parsedData = serializers.JSONField(source="parsed_data")
    errorMessage = serializers.CharField(source="error_message")
    startedAt = serializers.DateTimeField(source="started_at")
    completedAt = serializers.DateTimeField(source="completed_at")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobParseRun
        fields = [
            "id",
            "jobPostingId",
            "parserName",
            "parserVersion",
            "status",
            "rawOutput",
            "parsedData",
            "errorMessage",
            "startedAt",
            "completedAt",
            "createdAt",
        ]
        read_only_fields = fields


class JobRequirementSerializer(serializers.ModelSerializer):
    """Serializer for job requirements."""

    jobPostingId = serializers.UUIDField(source="job_posting_id")
    requirementText = serializers.CharField(source="requirement_text")
    sortOrder = serializers.IntegerField(source="sort_order")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobRequirement
        fields = [
            "id",
            "jobPostingId",
            "requirementText",
            "category",
            "sortOrder",
            "createdAt",
        ]
        read_only_fields = fields


class JobSkillSerializer(serializers.ModelSerializer):
    """Serializer for job skills with skill detail."""

    jobPostingId = serializers.UUIDField(source="job_posting_id")
    skillId = serializers.UUIDField(source="skill_id")
    skillName = serializers.CharField(source="skill.display_name", read_only=True)
    skillSlug = serializers.CharField(source="skill.slug", read_only=True)
    isRequired = serializers.BooleanField(source="is_required")
    mentionCount = serializers.IntegerField(source="mention_count")
    contextSnippet = serializers.CharField(source="context_snippet")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobSkill
        fields = [
            "id",
            "jobPostingId",
            "skillId",
            "skillName",
            "skillSlug",
            "isRequired",
            "mentionCount",
            "contextSnippet",
            "createdAt",
        ]
        read_only_fields = fields


class JobKeywordSerializer(serializers.ModelSerializer):
    """Serializer for job keywords."""

    jobPostingId = serializers.UUIDField(source="job_posting_id")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobKeyword
        fields = [
            "id",
            "jobPostingId",
            "keyword",
            "frequency",
            "createdAt",
        ]
        read_only_fields = fields
