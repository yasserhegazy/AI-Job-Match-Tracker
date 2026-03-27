from rest_framework import serializers

from apps.resumes.models import BaseResume, ResumeParseRun


class ResumeUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    title = serializers.CharField(max_length=255, required=False, default="")


class ResumeSummarySerializer(serializers.ModelSerializer):
    fileName = serializers.CharField(source="file_name")
    fileType = serializers.CharField(source="file_type")
    fileSizeBytes = serializers.IntegerField(source="file_size_bytes")
    isDefault = serializers.BooleanField(source="is_default")
    parsingStatus = serializers.CharField(source="parsing_status")
    uploadedAt = serializers.DateTimeField(source="uploaded_at")

    class Meta:
        model = BaseResume
        fields = [
            "id",
            "title",
            "fileName",
            "fileType",
            "fileSizeBytes",
            "isDefault",
            "parsingStatus",
            "uploadedAt",
        ]
        read_only_fields = fields


class ResumeDetailSerializer(serializers.ModelSerializer):
    fileName = serializers.CharField(source="file_name")
    fileType = serializers.CharField(source="file_type")
    fileSizeBytes = serializers.IntegerField(source="file_size_bytes")
    isDefault = serializers.BooleanField(source="is_default")
    parsingStatus = serializers.CharField(source="parsing_status")
    uploadedAt = serializers.DateTimeField(source="uploaded_at")
    archivedAt = serializers.DateTimeField(source="archived_at")
    checksum = serializers.CharField()

    class Meta:
        model = BaseResume
        fields = [
            "id",
            "title",
            "fileName",
            "fileType",
            "fileSizeBytes",
            "isDefault",
            "parsingStatus",
            "checksum",
            "uploadedAt",
            "archivedAt",
        ]
        read_only_fields = fields


class ResumeUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False)
    isDefault = serializers.BooleanField(required=False)


# --- Parse Run Serializers ---


class ParseRunSummarySerializer(serializers.ModelSerializer):
    """Lightweight serializer for parse run listings."""

    baseResumeId = serializers.UUIDField(source="base_resume_id")
    parserName = serializers.CharField(source="parser_name")
    parserVersion = serializers.CharField(source="parser_version")
    errorMessage = serializers.CharField(source="error_message")
    startedAt = serializers.DateTimeField(source="started_at")
    completedAt = serializers.DateTimeField(source="completed_at")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = ResumeParseRun
        fields = [
            "id",
            "baseResumeId",
            "parserName",
            "parserVersion",
            "status",
            "errorMessage",
            "startedAt",
            "completedAt",
            "createdAt",
        ]
        read_only_fields = fields


class ParseRunDetailSerializer(serializers.ModelSerializer):
    """Full serializer including parsed data for review."""

    baseResumeId = serializers.UUIDField(source="base_resume_id")
    parserName = serializers.CharField(source="parser_name")
    parserVersion = serializers.CharField(source="parser_version")
    parsedData = serializers.JSONField(source="parsed_data")
    errorMessage = serializers.CharField(source="error_message")
    startedAt = serializers.DateTimeField(source="started_at")
    completedAt = serializers.DateTimeField(source="completed_at")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = ResumeParseRun
        fields = [
            "id",
            "baseResumeId",
            "parserName",
            "parserVersion",
            "status",
            "parsedData",
            "errorMessage",
            "startedAt",
            "completedAt",
            "createdAt",
        ]
        read_only_fields = fields


class ConfirmParsedDataSerializer(serializers.Serializer):
    """Request body for confirming parsed data."""

    parsedData = serializers.DictField(required=True)
    updateSummary = serializers.BooleanField(required=False, default=False)

    def validate_parsedData(self, value):
        """Validate the parsed data structure."""
        allowed_keys = {"summary", "skills", "experiences", "education", "projects"}
        unknown_keys = set(value.keys()) - allowed_keys
        if unknown_keys:
            raise serializers.ValidationError(
                f"Unknown sections: {', '.join(unknown_keys)}"
            )

        # Validate skills is a list of dicts with 'name'
        skills = value.get("skills", [])
        if not isinstance(skills, list):
            raise serializers.ValidationError("'skills' must be a list.")
        for skill in skills:
            if not isinstance(skill, dict) or not skill.get("name"):
                raise serializers.ValidationError(
                    "Each skill must be an object with a 'name' field."
                )

        # Validate experiences is a list
        for section in ("experiences", "education", "projects"):
            section_data = value.get(section, [])
            if not isinstance(section_data, list):
                raise serializers.ValidationError(f"'{section}' must be a list.")

        return value
