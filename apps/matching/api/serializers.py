from rest_framework import serializers

from apps.matching.models import (
    JobAnalysis,
    JobAnalysisEvidence,
    JobAnalysisGap,
    JobAnalysisRun,
    JobAnalysisScoreComponent,
    JobAnalysisStrength,
)


# ---- Request Serializers ----


class RunAnalysisRequestSerializer(serializers.Serializer):
    baseResumeId = serializers.UUIDField()
    forceRegenerate = serializers.BooleanField(required=False, default=False)


# ---- Response Serializers ----


class ScoreComponentSerializer(serializers.ModelSerializer):
    componentName = serializers.CharField(source="component_name")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobAnalysisScoreComponent
        fields = ["id", "componentName", "score", "weight", "details", "createdAt"]
        read_only_fields = fields


class AnalysisRunSerializer(serializers.ModelSerializer):
    jobAnalysisId = serializers.UUIDField(source="job_analysis_id")
    runType = serializers.CharField(source="run_type")
    rawOutput = serializers.JSONField(source="raw_output")
    errorMessage = serializers.CharField(source="error_message")
    startedAt = serializers.DateTimeField(source="started_at")
    completedAt = serializers.DateTimeField(source="completed_at")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobAnalysisRun
        fields = [
            "id",
            "jobAnalysisId",
            "runType",
            "status",
            "score",
            "rawOutput",
            "errorMessage",
            "startedAt",
            "completedAt",
            "createdAt",
        ]
        read_only_fields = fields


class AnalysisSummarySerializer(serializers.ModelSerializer):
    jobPostingId = serializers.UUIDField(source="job_posting_id")
    baseResumeId = serializers.UUIDField(source="base_resume_id")
    overallScore = serializers.DecimalField(
        source="overall_score", max_digits=5, decimal_places=2,
    )
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = JobAnalysis
        fields = [
            "id",
            "jobPostingId",
            "baseResumeId",
            "overallScore",
            "status",
            "summary",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class AnalysisDetailSerializer(serializers.ModelSerializer):
    jobPostingId = serializers.UUIDField(source="job_posting_id")
    baseResumeId = serializers.UUIDField(source="base_resume_id")
    overallScore = serializers.DecimalField(
        source="overall_score", max_digits=5, decimal_places=2,
    )
    modelName = serializers.CharField(source="model_name")
    tokenUsage = serializers.JSONField(source="token_usage")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")
    scoreComponents = ScoreComponentSerializer(
        source="score_components", many=True, read_only=True,
    )
    runs = AnalysisRunSerializer(many=True, read_only=True)

    class Meta:
        model = JobAnalysis
        fields = [
            "id",
            "jobPostingId",
            "baseResumeId",
            "overallScore",
            "status",
            "summary",
            "recommendations",
            "modelName",
            "tokenUsage",
            "scoreComponents",
            "runs",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class StrengthSerializer(serializers.ModelSerializer):
    jobAnalysisId = serializers.UUIDField(source="job_analysis_id")
    sortOrder = serializers.IntegerField(source="sort_order")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobAnalysisStrength
        fields = [
            "id",
            "jobAnalysisId",
            "title",
            "description",
            "category",
            "sortOrder",
            "createdAt",
        ]
        read_only_fields = fields


class GapSerializer(serializers.ModelSerializer):
    jobAnalysisId = serializers.UUIDField(source="job_analysis_id")
    sortOrder = serializers.IntegerField(source="sort_order")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobAnalysisGap
        fields = [
            "id",
            "jobAnalysisId",
            "title",
            "description",
            "severity",
            "suggestion",
            "category",
            "sortOrder",
            "createdAt",
        ]
        read_only_fields = fields


class EvidenceSerializer(serializers.ModelSerializer):
    jobAnalysisId = serializers.UUIDField(source="job_analysis_id")
    evidenceType = serializers.CharField(source="evidence_type")
    sourceEntityType = serializers.CharField(source="source_entity_type")
    sourceEntityId = serializers.UUIDField(source="source_entity_id")
    targetRequirementId = serializers.UUIDField(
        source="target_requirement_id", allow_null=True,
    )
    relevanceScore = serializers.DecimalField(
        source="relevance_score", max_digits=3, decimal_places=2, allow_null=True,
    )
    isInferred = serializers.BooleanField(source="is_inferred")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = JobAnalysisEvidence
        fields = [
            "id",
            "jobAnalysisId",
            "evidenceType",
            "sourceEntityType",
            "sourceEntityId",
            "targetRequirementId",
            "relevanceScore",
            "explanation",
            "isInferred",
            "createdAt",
        ]
        read_only_fields = fields
