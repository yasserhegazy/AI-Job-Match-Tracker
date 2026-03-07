from django.conf import settings
from django.db import models

from apps.common.models import BaseModel


class CandidateProfile(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    full_name = models.CharField(max_length=255)
    headline = models.CharField(max_length=255, blank=True, default="")
    summary = models.TextField(blank=True, default="")
    location_text = models.CharField(max_length=255, blank=True, default="")
    country_code = models.CharField(max_length=10, blank=True, default="")
    years_of_experience = models.DecimalField(
        max_digits=4, decimal_places=1, null=True, blank=True
    )
    work_mode_preference = models.CharField(max_length=30, blank=True, default="")
    linkedin_url = models.URLField(blank=True, default="")
    github_url = models.URLField(blank=True, default="")
    portfolio_url = models.URLField(blank=True, default="")

    class Meta:
        db_table = "candidate_profiles"

    def __str__(self):
        return f"{self.full_name} ({self.user.email})"


class ProfileTargetRole(BaseModel):
    profile = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="target_roles"
    )
    role_name = models.CharField(max_length=100)
    priority = models.SmallIntegerField(default=1)

    class Meta:
        db_table = "profile_target_roles"
        ordering = ["priority", "created_at"]

    def __str__(self):
        return self.role_name


class Skill(BaseModel):
    slug = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=50, blank=True, default="")

    class Meta:
        db_table = "skills"
        ordering = ["display_name"]

    def __str__(self):
        return self.display_name


class ProfileSkill(BaseModel):
    profile = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="skills"
    )
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="profile_skills"
    )
    proficiency_level = models.CharField(max_length=30, blank=True, default="")
    years_used = models.DecimalField(
        max_digits=4, decimal_places=1, null=True, blank=True
    )
    source = models.CharField(max_length=30, default="manual")
    is_primary = models.BooleanField(default=False)

    class Meta:
        db_table = "profile_skills"
        unique_together = [("profile", "skill", "source")]

    def __str__(self):
        return f"{self.profile.full_name} - {self.skill.display_name}"


class ProfileExperience(BaseModel):
    profile = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="experiences"
    )
    company_name = models.CharField(max_length=255)
    title = models.CharField(max_length=255)
    employment_type = models.CharField(max_length=50, blank=True, default="")
    location_text = models.CharField(max_length=255, blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True, default="")
    source = models.CharField(max_length=30, default="manual")
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "profile_experiences"
        ordering = ["-is_current", "-start_date", "sort_order"]

    def __str__(self):
        return f"{self.title} at {self.company_name}"


class ProfileEducation(BaseModel):
    profile = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="education"
    )
    institution_name = models.CharField(max_length=255)
    degree_name = models.CharField(max_length=255, blank=True, default="")
    field_of_study = models.CharField(max_length=255, blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    grade_text = models.CharField(max_length=100, blank=True, default="")
    description = models.TextField(blank=True, default="")
    source = models.CharField(max_length=30, default="manual")
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "profile_education"
        ordering = ["-end_date", "sort_order"]

    def __str__(self):
        return f"{self.degree_name} at {self.institution_name}"


class ProfileProject(BaseModel):
    profile = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="projects"
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    repo_url = models.URLField(blank=True, default="")
    demo_url = models.URLField(blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=30, default="manual")
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "profile_projects"
        ordering = ["sort_order", "-start_date"]

    def __str__(self):
        return self.name
