from rest_framework import serializers

from apps.resumes.models import BaseResume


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
