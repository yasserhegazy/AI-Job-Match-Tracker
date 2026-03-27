from django.conf import settings
from django.db import models

from apps.common.enums import AnalysisStatus, GapSeverity
from apps.common.models import BaseModel


class JobAnalysis(BaseModel):
    job_posting = models.ForeignKey(
        "jobs.JobPosting",
        on_delete=models.CASCADE,
        related_name="analyses",
    )
    base_resume = models.ForeignKey(
        "resumes.BaseResume",
        on_delete=models.CASCADE,
        related_name="analyses",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_analyses",
    )
    overall_score = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
    )
    status = models.CharField(
        max_length=30,
        choices=AnalysisStatus.choices,
        default=AnalysisStatus.PENDING,
    )
    summary = models.TextField(blank=True, default="")
    recommendations = models.JSONField(null=True, blank=True)
    model_name = models.CharField(max_length=100, blank=True, default="")
    token_usage = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "job_analyses"
        unique_together = [("job_posting", "base_resume")]
        ordering = ["-created_at"]

    def __str__(self):
        return f"Analysis({self.job_posting_id}) - {self.status}"


class JobAnalysisRun(BaseModel):
    job_analysis = models.ForeignKey(
        JobAnalysis,
        on_delete=models.CASCADE,
        related_name="runs",
    )
    run_type = models.CharField(max_length=50)
    status = models.CharField(
        max_length=30,
        choices=AnalysisStatus.choices,
        default=AnalysisStatus.PENDING,
    )
    score = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
    )
    raw_output = models.JSONField(null=True, blank=True)
    error_message = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "job_analysis_runs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Run({self.run_type}) - {self.status}"


class JobAnalysisScoreComponent(BaseModel):
    job_analysis = models.ForeignKey(
        JobAnalysis,
        on_delete=models.CASCADE,
        related_name="score_components",
    )
    component_name = models.CharField(max_length=100)
    score = models.DecimalField(max_digits=5, decimal_places=2)
    weight = models.DecimalField(max_digits=3, decimal_places=2, default=1.0)
    details = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "job_analysis_score_components"
        unique_together = [("job_analysis", "component_name")]

    def __str__(self):
        return f"{self.component_name}: {self.score:.2f}"


class JobAnalysisStrength(BaseModel):
    job_analysis = models.ForeignKey(
        JobAnalysis,
        on_delete=models.CASCADE,
        related_name="strengths",
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=50, blank=True, default="")
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "job_analysis_strengths"
        ordering = ["sort_order", "created_at"]

    def __str__(self):
        return self.title


class JobAnalysisGap(BaseModel):
    job_analysis = models.ForeignKey(
        JobAnalysis,
        on_delete=models.CASCADE,
        related_name="gaps",
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    severity = models.CharField(
        max_length=30,
        choices=GapSeverity.choices,
        default=GapSeverity.MEDIUM,
    )
    suggestion = models.TextField(blank=True, default="")
    category = models.CharField(max_length=50, blank=True, default="")
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "job_analysis_gaps"
        ordering = ["sort_order", "created_at"]

    def __str__(self):
        return f"{self.title} ({self.severity})"


class JobAnalysisEvidence(BaseModel):
    job_analysis = models.ForeignKey(
        JobAnalysis,
        on_delete=models.CASCADE,
        related_name="evidence",
    )
    evidence_type = models.CharField(max_length=50)
    source_entity_type = models.CharField(max_length=50)
    source_entity_id = models.UUIDField()
    target_requirement = models.ForeignKey(
        "jobs.JobRequirement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evidence",
    )
    relevance_score = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
    )
    explanation = models.TextField(blank=True, default="")
    is_inferred = models.BooleanField(default=False)

    class Meta:
        db_table = "job_analysis_evidence"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.evidence_type}: {self.source_entity_type}"
