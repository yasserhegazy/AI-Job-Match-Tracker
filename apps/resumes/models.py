from django.conf import settings
from django.db import models

from apps.common.models import BaseModel


class BaseResume(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resumes",
    )
    profile = models.ForeignKey(
        "profiles.CandidateProfile",
        on_delete=models.CASCADE,
        related_name="resumes",
    )
    title = models.CharField(max_length=255)
    file_name = models.CharField(max_length=255)
    file_path = models.TextField()
    file_type = models.CharField(max_length=20)
    file_size_bytes = models.BigIntegerField(null=True, blank=True)
    checksum = models.CharField(max_length=128, blank=True, default="")
    is_default = models.BooleanField(default=False)
    parsing_status = models.CharField(max_length=30, default="pending")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "base_resumes"
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.title} ({self.file_name})"

    @property
    def is_archived(self):
        return self.archived_at is not None
