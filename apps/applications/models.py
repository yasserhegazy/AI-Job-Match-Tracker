from django.conf import settings
from django.db import models

from apps.common.enums import ApplicationStatus, EventType, NoteType
from apps.common.models import BaseModel


class Application(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    job_posting = models.ForeignKey(
        "jobs.JobPosting",
        on_delete=models.CASCADE,
        related_name="applications",
    )
    resume_version = models.ForeignKey(
        "generation.ResumeVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
    )
    cover_letter = models.ForeignKey(
        "generation.CoverLetter",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
    )
    status = models.CharField(
        max_length=50,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.SAVED,
    )
    applied_at = models.DateTimeField(null=True, blank=True)
    response_at = models.DateTimeField(null=True, blank=True)
    next_step = models.TextField(blank=True, default="")
    notes_count = models.IntegerField(default=0)
    is_archived = models.BooleanField(default=False)

    class Meta:
        db_table = "applications"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "job_posting"],
                name="unique_user_job_posting",
            ),
        ]

    def __str__(self):
        return f"Application({self.user_id} → {self.job_posting_id}) - {self.status}"


class ApplicationStatusHistory(BaseModel):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    from_status = models.CharField(max_length=50, blank=True, default="")
    to_status = models.CharField(max_length=50)
    changed_by = models.CharField(max_length=50, default="user")
    note = models.TextField(blank=True, default="")

    class Meta:
        db_table = "application_status_history"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.from_status} → {self.to_status}"


class ApplicationNote(BaseModel):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="notes",
    )
    content = models.TextField()
    note_type = models.CharField(
        max_length=50,
        choices=NoteType.choices,
        default=NoteType.GENERAL,
    )
    is_pinned = models.BooleanField(default=False)

    class Meta:
        db_table = "application_notes"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Note({self.note_type}) on {self.application_id}"


class ApplicationEvent(BaseModel):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="events",
    )
    event_type = models.CharField(
        max_length=50,
        choices=EventType.choices,
    )
    event_data = models.JSONField(default=dict)
    description = models.TextField()
    occurred_at = models.DateTimeField()

    class Meta:
        db_table = "application_events"
        ordering = ["-occurred_at"]

    def __str__(self):
        return f"{self.event_type}: {self.description}"
