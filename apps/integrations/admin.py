from django.contrib import admin

from .models import (
    ConnectedAccount,
    GitHubRepository,
    GitHubRepositorySkill,
    IntegrationSyncRun,
    LinkedInProfileSnapshot,
)


@admin.register(ConnectedAccount)
class ConnectedAccountAdmin(admin.ModelAdmin):
    list_display = ("user", "provider", "display_name", "is_active", "connected_at", "last_synced_at")
    list_filter = ("provider", "is_active")
    search_fields = ("user__email", "display_name", "email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(IntegrationSyncRun)
class IntegrationSyncRunAdmin(admin.ModelAdmin):
    list_display = ("connected_account", "sync_type", "status", "items_synced", "started_at", "completed_at")
    list_filter = ("sync_type", "status")
    readonly_fields = ("created_at", "updated_at")


@admin.register(GitHubRepository)
class GitHubRepositoryAdmin(admin.ModelAdmin):
    list_display = ("full_name", "primary_language", "stargazers_count", "is_selected", "synced_at")
    list_filter = ("is_selected", "fork", "primary_language")
    search_fields = ("name", "full_name")
    readonly_fields = ("created_at", "updated_at")


@admin.register(GitHubRepositorySkill)
class GitHubRepositorySkillAdmin(admin.ModelAdmin):
    list_display = ("repository", "skill", "confidence", "source")
    list_filter = ("source",)
    readonly_fields = ("created_at",)


@admin.register(LinkedInProfileSnapshot)
class LinkedInProfileSnapshotAdmin(admin.ModelAdmin):
    list_display = ("connected_account", "headline", "current_company", "current_title", "snapshot_at")
    readonly_fields = ("created_at", "updated_at")
