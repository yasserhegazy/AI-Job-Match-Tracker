from django.conf import settings
from django.db import models

from apps.common.enums import OAuthProvider, SyncStatus, SyncType
from apps.common.models import BaseModel


class ConnectedAccount(BaseModel):
    """An OAuth-connected third-party account (GitHub, LinkedIn, etc.)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="connected_accounts",
    )
    provider = models.CharField(max_length=50, choices=OAuthProvider.choices)
    provider_user_id = models.CharField(max_length=255)
    display_name = models.CharField(max_length=255, blank=True, null=True)
    email = models.CharField(max_length=255, blank=True, null=True)
    access_token_encrypted = models.TextField(blank=True, null=True)
    refresh_token_encrypted = models.TextField(blank=True, null=True)
    token_expires_at = models.DateTimeField(blank=True, null=True)
    scopes = models.TextField(blank=True, null=True)
    connected_at = models.DateTimeField()
    last_synced_at = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "connected_accounts"
        unique_together = [("user", "provider")]
        ordering = ["-connected_at"]

    def __str__(self):
        return f"{self.provider} — {self.display_name or self.provider_user_id}"


class IntegrationSyncRun(BaseModel):
    """A record of a single sync execution for a connected account."""

    connected_account = models.ForeignKey(
        ConnectedAccount,
        on_delete=models.CASCADE,
        related_name="sync_runs",
    )
    sync_type = models.CharField(max_length=50, choices=SyncType.choices)
    status = models.CharField(
        max_length=30,
        choices=SyncStatus.choices,
        default=SyncStatus.PENDING,
    )
    items_synced = models.IntegerField(default=0)
    raw_payload = models.JSONField(blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "integration_sync_runs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.connected_account.provider} {self.sync_type} — {self.status}"


class GitHubRepository(BaseModel):
    """A GitHub repository synced from a connected GitHub account."""

    connected_account = models.ForeignKey(
        ConnectedAccount,
        on_delete=models.CASCADE,
        related_name="github_repositories",
    )
    github_repo_id = models.BigIntegerField()
    name = models.CharField(max_length=255)
    full_name = models.CharField(max_length=512)
    description = models.TextField(blank=True, null=True)
    primary_language = models.CharField(max_length=100, blank=True, null=True)
    topics = models.JSONField(default=list, blank=True)
    stargazers_count = models.IntegerField(default=0)
    fork = models.BooleanField(default=False)
    html_url = models.TextField()
    is_selected = models.BooleanField(default=False)
    last_pushed_at = models.DateTimeField(blank=True, null=True)
    synced_at = models.DateTimeField()

    class Meta:
        db_table = "github_repositories"
        unique_together = [("connected_account", "github_repo_id")]
        ordering = ["-stargazers_count", "name"]

    def __str__(self):
        return self.full_name


class GitHubRepositorySkill(BaseModel):
    """A skill inferred from a GitHub repository (language, topic, etc.)."""

    repository = models.ForeignKey(
        GitHubRepository,
        on_delete=models.CASCADE,
        related_name="repository_skills",
    )
    skill = models.ForeignKey(
        "profiles.Skill",
        on_delete=models.CASCADE,
        related_name="github_repository_skills",
    )
    confidence = models.DecimalField(max_digits=3, decimal_places=2, default=0.5)
    source = models.CharField(max_length=50, default="language")

    class Meta:
        db_table = "github_repository_skills"
        unique_together = [("repository", "skill")]

    def __str__(self):
        return f"{self.repository.name} — {self.skill.display_name}"


class LinkedInProfileSnapshot(BaseModel):
    """A snapshot of a LinkedIn profile at a point in time."""

    connected_account = models.ForeignKey(
        ConnectedAccount,
        on_delete=models.CASCADE,
        related_name="linkedin_snapshots",
    )
    raw_payload = models.JSONField()
    headline = models.CharField(max_length=512, blank=True, null=True)
    summary = models.TextField(blank=True, null=True)
    current_company = models.CharField(max_length=255, blank=True, null=True)
    current_title = models.CharField(max_length=255, blank=True, null=True)
    location_text = models.CharField(max_length=255, blank=True, null=True)
    snapshot_at = models.DateTimeField()

    class Meta:
        db_table = "linkedin_profile_snapshots"
        ordering = ["-snapshot_at"]

    def __str__(self):
        return f"LinkedIn snapshot — {self.headline or self.connected_account}"
