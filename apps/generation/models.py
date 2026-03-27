from django.conf import settings
from django.db import models

from apps.common.enums import (
    ChangeType,
    CoverLetterTone,
    GenerationStatus,
    SectionType,
)
from apps.common.models import BaseModel


class ResumeVersion(BaseModel):
    base_resume = models.ForeignKey(
        "resumes.BaseResume",
        on_delete=models.CASCADE,
        related_name="versions",
    )
    job_posting = models.ForeignKey(
        "jobs.JobPosting",
        on_delete=models.CASCADE,
        related_name="resume_versions",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resume_versions",
    )
    version_label = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(
        max_length=30,
        choices=GenerationStatus.choices,
        default=GenerationStatus.PENDING,
    )
    content = models.JSONField(default=dict)
    ats_score = models.IntegerField(null=True, blank=True)
    ats_recommendations = models.JSONField(null=True, blank=True)
    model_name = models.CharField(max_length=100, blank=True, null=True)
    token_usage = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "resume_versions"
        ordering = ["-created_at"]
        unique_together = [("base_resume", "job_posting")]

    def __str__(self):
        label = self.version_label or "Untitled"
        return f"ResumeVersion({label}) - {self.status}"


class ResumeVersionSection(BaseModel):
    resume_version = models.ForeignKey(
        ResumeVersion,
        on_delete=models.CASCADE,
        related_name="sections",
    )
    section_type = models.CharField(
        max_length=50,
        choices=SectionType.choices,
    )
    original_content = models.JSONField(null=True, blank=True)
    tailored_content = models.JSONField(null=True, blank=True)
    is_modified = models.BooleanField(default=False)
    user_edited = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "resume_version_sections"
        ordering = ["sort_order", "created_at"]
        unique_together = [("resume_version", "section_type")]

    def __str__(self):
        return f"{self.section_type} – version {self.resume_version_id}"


class ResumeVersionChange(BaseModel):
    resume_version_section = models.ForeignKey(
        ResumeVersionSection,
        on_delete=models.CASCADE,
        related_name="changes",
    )
    change_type = models.CharField(
        max_length=50,
        choices=ChangeType.choices,
    )
    field_path = models.CharField(max_length=255, blank=True, null=True)
    original_value = models.TextField(blank=True, null=True)
    new_value = models.TextField(blank=True, null=True)
    reason = models.TextField(blank=True, null=True)

    class Meta:
        db_table = "resume_version_changes"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.change_type} on {self.field_path or 'N/A'}"


class CoverLetter(BaseModel):
    job_posting = models.ForeignKey(
        "jobs.JobPosting",
        on_delete=models.CASCADE,
        related_name="cover_letters",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cover_letters",
    )
    job_analysis = models.ForeignKey(
        "matching.JobAnalysis",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cover_letters",
    )
    tone = models.CharField(
        max_length=50,
        choices=CoverLetterTone.choices,
        default=CoverLetterTone.PROFESSIONAL,
    )
    status = models.CharField(
        max_length=30,
        choices=GenerationStatus.choices,
        default=GenerationStatus.PENDING,
    )
    content = models.TextField(blank=True, null=True)
    content_html = models.TextField(blank=True, null=True)
    model_name = models.CharField(max_length=100, blank=True, null=True)
    token_usage = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "cover_letters"
        ordering = ["-created_at"]

    def __str__(self):
        return f"CoverLetter for {self.job_posting} ({self.tone})"


class GeneratedArtifactRun(BaseModel):
    ARTIFACT_TYPE_CHOICES = [
        ("resume_version", "Resume Version"),
        ("cover_letter", "Cover Letter"),
    ]

    artifact_type = models.CharField(max_length=50, choices=ARTIFACT_TYPE_CHOICES)
    artifact_id = models.UUIDField()
    status = models.CharField(
        max_length=30,
        choices=GenerationStatus.choices,
        default=GenerationStatus.PENDING,
    )
    model_name = models.CharField(max_length=100, blank=True, null=True)
    prompt_tokens = models.IntegerField(null=True, blank=True)
    completion_tokens = models.IntegerField(null=True, blank=True)
    total_tokens = models.IntegerField(null=True, blank=True)
    cost_estimate = models.DecimalField(
        max_digits=10, decimal_places=6, null=True, blank=True
    )
    error_message = models.TextField(blank=True, null=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "generated_artifact_runs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"ArtifactRun({self.artifact_type}/{self.artifact_id}) - {self.status}"
