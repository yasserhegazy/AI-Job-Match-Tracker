from rest_framework import serializers

from apps.generation.models import (
    CoverLetter,
    GeneratedArtifactRun,
    ResumeVersion,
    ResumeVersionChange,
    ResumeVersionSection,
)


# ---------------------------------------------------------------------------
# Resume Version serializers
# ---------------------------------------------------------------------------


class CreateResumeVersionSerializer(serializers.Serializer):
    """Request body for POST /jobs/{jobId}/resume-versions."""

    baseResumeId = serializers.UUIDField()


class ResumeVersionSummarySerializer(serializers.ModelSerializer):
    baseResumeId = serializers.UUIDField(source="base_resume_id")
    jobPostingId = serializers.UUIDField(source="job_posting_id")
    versionLabel = serializers.CharField(source="version_label")
    atsScore = serializers.IntegerField(source="ats_score")
    atsRecommendations = serializers.JSONField(source="ats_recommendations")
    modelName = serializers.CharField(source="model_name")
    tokenUsage = serializers.JSONField(source="token_usage")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = ResumeVersion
        fields = [
            "id",
            "baseResumeId",
            "jobPostingId",
            "versionLabel",
            "status",
            "atsScore",
            "atsRecommendations",
            "modelName",
            "tokenUsage",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class ResumeVersionChangeSerializer(serializers.ModelSerializer):
    changeType = serializers.CharField(source="change_type")
    fieldPath = serializers.CharField(source="field_path")
    originalValue = serializers.CharField(source="original_value")
    newValue = serializers.CharField(source="new_value")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = ResumeVersionChange
        fields = [
            "id",
            "changeType",
            "fieldPath",
            "originalValue",
            "newValue",
            "reason",
            "createdAt",
        ]
        read_only_fields = fields


class ResumeVersionSectionSerializer(serializers.ModelSerializer):
    resumeVersionId = serializers.UUIDField(source="resume_version_id")
    sectionType = serializers.CharField(source="section_type")
    originalContent = serializers.JSONField(source="original_content")
    tailoredContent = serializers.JSONField(source="tailored_content")
    isModified = serializers.BooleanField(source="is_modified")
    userEdited = serializers.BooleanField(source="user_edited")
    sortOrder = serializers.IntegerField(source="sort_order")
    changes = ResumeVersionChangeSerializer(many=True, read_only=True)
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = ResumeVersionSection
        fields = [
            "id",
            "resumeVersionId",
            "sectionType",
            "originalContent",
            "tailoredContent",
            "isModified",
            "userEdited",
            "sortOrder",
            "changes",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class ResumeVersionDetailSerializer(serializers.ModelSerializer):
    baseResumeId = serializers.UUIDField(source="base_resume_id")
    jobPostingId = serializers.UUIDField(source="job_posting_id")
    versionLabel = serializers.CharField(source="version_label")
    atsScore = serializers.IntegerField(source="ats_score")
    atsRecommendations = serializers.JSONField(source="ats_recommendations")
    modelName = serializers.CharField(source="model_name")
    tokenUsage = serializers.JSONField(source="token_usage")
    sections = ResumeVersionSectionSerializer(many=True, read_only=True)
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = ResumeVersion
        fields = [
            "id",
            "baseResumeId",
            "jobPostingId",
            "versionLabel",
            "status",
            "content",
            "atsScore",
            "atsRecommendations",
            "modelName",
            "tokenUsage",
            "sections",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class UpdateResumeVersionSerializer(serializers.Serializer):
    """Request body for PATCH /resume-versions/{versionId}."""

    versionLabel = serializers.CharField(max_length=100, required=False)


class UpdateSectionSerializer(serializers.Serializer):
    """Request body for PATCH .../sections/{sectionId}."""

    tailoredContent = serializers.JSONField(required=True)


# ---------------------------------------------------------------------------
# Cover Letter serializers
# ---------------------------------------------------------------------------


class CreateCoverLetterSerializer(serializers.Serializer):
    """Request body for POST /jobs/{jobId}/cover-letters."""

    tone = serializers.ChoiceField(
        choices=["professional", "enthusiastic", "technical", "conversational"],
        default="professional",
    )
    analysisId = serializers.UUIDField(required=False, allow_null=True)


class CoverLetterSummarySerializer(serializers.ModelSerializer):
    jobPostingId = serializers.UUIDField(source="job_posting_id")
    jobAnalysisId = serializers.UUIDField(source="job_analysis_id")
    modelName = serializers.CharField(source="model_name")
    tokenUsage = serializers.JSONField(source="token_usage")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = CoverLetter
        fields = [
            "id",
            "jobPostingId",
            "jobAnalysisId",
            "tone",
            "status",
            "modelName",
            "tokenUsage",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class CoverLetterDetailSerializer(serializers.ModelSerializer):
    jobPostingId = serializers.UUIDField(source="job_posting_id")
    jobAnalysisId = serializers.UUIDField(source="job_analysis_id")
    contentHtml = serializers.CharField(source="content_html")
    modelName = serializers.CharField(source="model_name")
    tokenUsage = serializers.JSONField(source="token_usage")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = CoverLetter
        fields = [
            "id",
            "jobPostingId",
            "jobAnalysisId",
            "tone",
            "status",
            "content",
            "contentHtml",
            "modelName",
            "tokenUsage",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class UpdateCoverLetterSerializer(serializers.Serializer):
    """Request body for PATCH /cover-letters/{letterId}."""

    content = serializers.CharField(required=False)
    contentHtml = serializers.CharField(required=False)


# ---------------------------------------------------------------------------
# Artifact Run serializer
# ---------------------------------------------------------------------------


class GeneratedArtifactRunSerializer(serializers.ModelSerializer):
    artifactType = serializers.CharField(source="artifact_type")
    artifactId = serializers.UUIDField(source="artifact_id")
    modelName = serializers.CharField(source="model_name")
    promptTokens = serializers.IntegerField(source="prompt_tokens")
    completionTokens = serializers.IntegerField(source="completion_tokens")
    totalTokens = serializers.IntegerField(source="total_tokens")
    costEstimate = serializers.DecimalField(
        source="cost_estimate", max_digits=10, decimal_places=6
    )
    errorMessage = serializers.CharField(source="error_message")
    startedAt = serializers.DateTimeField(source="started_at")
    completedAt = serializers.DateTimeField(source="completed_at")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = GeneratedArtifactRun
        fields = [
            "id",
            "artifactType",
            "artifactId",
            "status",
            "modelName",
            "promptTokens",
            "completionTokens",
            "totalTokens",
            "costEstimate",
            "errorMessage",
            "startedAt",
            "completedAt",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields
