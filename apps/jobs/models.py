from django.conf import settings
from django.db import models

from apps.common.enums import ParseStatus
from apps.common.models import BaseModel


class SourceType(models.TextChoices):
    TEXT = "text", "Text"
    URL = "url", "URL"


class WorkModel(models.TextChoices):
    REMOTE = "remote", "Remote"
    HYBRID = "hybrid", "Hybrid"
    ONSITE = "onsite", "Onsite"


class ExperienceLevel(models.TextChoices):
    JUNIOR = "junior", "Junior"
    MID = "mid", "Mid"
    SENIOR = "senior", "Senior"
    LEAD = "lead", "Lead"
    PRINCIPAL = "principal", "Principal"


class RequirementCategory(models.TextChoices):
    MUST_HAVE = "must_have", "Must Have"
    NICE_TO_HAVE = "nice_to_have", "Nice to Have"
    RESPONSIBILITY = "responsibility", "Responsibility"


class JobPosting(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_postings",
    )
    source_type = models.CharField(max_length=30, choices=SourceType.choices)
    source_url = models.TextField(blank=True, default="")
    raw_content = models.TextField(blank=True, default="")
    title = models.CharField(max_length=255, blank=True, default="")
    company_name = models.CharField(max_length=255, blank=True, default="")
    location_text = models.CharField(max_length=255, blank=True, default="")
    work_model = models.CharField(max_length=50, blank=True, default="")
    employment_type = models.CharField(max_length=50, blank=True, default="")
    experience_level = models.CharField(max_length=50, blank=True, default="")
    salary_min = models.IntegerField(null=True, blank=True)
    salary_max = models.IntegerField(null=True, blank=True)
    salary_currency = models.CharField(max_length=10, blank=True, default="")
    description_clean = models.TextField(blank=True, default="")
    parsing_status = models.CharField(
        max_length=30,
        choices=ParseStatus.choices,
        default=ParseStatus.PENDING,
    )
    is_archived = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "job_postings"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title or 'Untitled'} at {self.company_name or 'Unknown'}"


class JobParseRun(BaseModel):
    job_posting = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name="parse_runs",
    )
    parser_name = models.CharField(max_length=100, default="rules_v1")
    parser_version = models.CharField(max_length=50, blank=True, default="")
    status = models.CharField(
        max_length=30,
        choices=ParseStatus.choices,
        default=ParseStatus.PENDING,
    )
    raw_output = models.JSONField(null=True, blank=True)
    parsed_data = models.JSONField(null=True, blank=True)
    error_message = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "job_parse_runs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"ParseRun({self.job_posting}) - {self.status}"


class JobRequirement(BaseModel):
    job_posting = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name="requirements",
    )
    requirement_text = models.TextField()
    category = models.CharField(max_length=50, choices=RequirementCategory.choices)
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "job_requirements"
        ordering = ["sort_order", "created_at"]

    def __str__(self):
        return f"{self.category}: {self.requirement_text[:60]}"


class JobSkill(BaseModel):
    job_posting = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name="job_skills",
    )
    skill = models.ForeignKey(
        "profiles.Skill",
        on_delete=models.CASCADE,
        related_name="job_skills",
    )
    is_required = models.BooleanField(default=True)
    mention_count = models.IntegerField(default=1)
    context_snippet = models.TextField(blank=True, default="")

    class Meta:
        db_table = "job_skills"
        unique_together = [("job_posting", "skill")]

    def __str__(self):
        return f"{self.job_posting} - {self.skill}"


class JobKeyword(BaseModel):
    job_posting = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name="keywords",
    )
    keyword = models.CharField(max_length=100)
    frequency = models.IntegerField(default=1)

    class Meta:
        db_table = "job_keywords"
        unique_together = [("job_posting", "keyword")]

    def __str__(self):
        return f"{self.keyword} ({self.frequency})"
