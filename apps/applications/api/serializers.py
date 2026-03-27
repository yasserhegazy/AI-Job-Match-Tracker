from rest_framework import serializers

from apps.applications.models import Application, ApplicationEvent, ApplicationNote, ApplicationStatusHistory


# --- Write Serializers ---


class ApplicationCreateSerializer(serializers.Serializer):
    jobPostingId = serializers.UUIDField()
    status = serializers.CharField(max_length=50, required=False, default="saved")


class ApplicationUpdateSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=50, required=False)
    nextStep = serializers.CharField(required=False, allow_blank=True)
    resumeVersionId = serializers.UUIDField(required=False, allow_null=True)
    coverLetterId = serializers.UUIDField(required=False, allow_null=True)


class NoteCreateSerializer(serializers.Serializer):
    content = serializers.CharField()
    noteType = serializers.CharField(max_length=50, required=False, default="general")


class NoteUpdateSerializer(serializers.Serializer):
    content = serializers.CharField(required=False)
    noteType = serializers.CharField(max_length=50, required=False)
    isPinned = serializers.BooleanField(required=False)


# --- Read Serializers ---


class ApplicationListSerializer(serializers.ModelSerializer):
    jobPostingId = serializers.UUIDField(source="job_posting_id")
    resumeVersionId = serializers.UUIDField(source="resume_version_id")
    coverLetterId = serializers.UUIDField(source="cover_letter_id")
    appliedAt = serializers.DateTimeField(source="applied_at")
    responseAt = serializers.DateTimeField(source="response_at")
    nextStep = serializers.CharField(source="next_step")
    notesCount = serializers.IntegerField(source="notes_count")
    isArchived = serializers.BooleanField(source="is_archived")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = Application
        fields = [
            "id",
            "jobPostingId",
            "resumeVersionId",
            "coverLetterId",
            "status",
            "appliedAt",
            "responseAt",
            "nextStep",
            "notesCount",
            "isArchived",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class ApplicationDetailSerializer(ApplicationListSerializer):
    """Extends list serializer — same fields for now, ready for nested data later."""

    pass


class NoteSerializer(serializers.ModelSerializer):
    applicationId = serializers.UUIDField(source="application_id")
    noteType = serializers.CharField(source="note_type")
    isPinned = serializers.BooleanField(source="is_pinned")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = ApplicationNote
        fields = [
            "id",
            "applicationId",
            "content",
            "noteType",
            "isPinned",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class StatusHistorySerializer(serializers.ModelSerializer):
    applicationId = serializers.UUIDField(source="application_id")
    fromStatus = serializers.CharField(source="from_status")
    toStatus = serializers.CharField(source="to_status")
    changedBy = serializers.CharField(source="changed_by")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = ApplicationStatusHistory
        fields = [
            "id",
            "applicationId",
            "fromStatus",
            "toStatus",
            "changedBy",
            "note",
            "createdAt",
        ]
        read_only_fields = fields


class EventSerializer(serializers.ModelSerializer):
    applicationId = serializers.UUIDField(source="application_id")
    eventType = serializers.CharField(source="event_type")
    eventData = serializers.JSONField(source="event_data")
    occurredAt = serializers.DateTimeField(source="occurred_at")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = ApplicationEvent
        fields = [
            "id",
            "applicationId",
            "eventType",
            "eventData",
            "description",
            "occurredAt",
            "createdAt",
        ]
        read_only_fields = fields
