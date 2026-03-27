from rest_framework import serializers

from apps.integrations.models import (
    ConnectedAccount,
    GitHubRepository,
    IntegrationSyncRun,
)


# ── Request Serializers ───────────────────────────────


class OAuthCallbackSerializer(serializers.Serializer):
    code = serializers.CharField()
    state = serializers.CharField()


class RepoUpdateSerializer(serializers.Serializer):
    isSelected = serializers.BooleanField(source="is_selected")


# ── Response Serializers ──────────────────────────────


class ConnectedAccountSerializer(serializers.ModelSerializer):
    providerUserId = serializers.CharField(source="provider_user_id")
    displayName = serializers.CharField(source="display_name")
    tokenExpiresAt = serializers.DateTimeField(source="token_expires_at")
    connectedAt = serializers.DateTimeField(source="connected_at")
    lastSyncedAt = serializers.DateTimeField(source="last_synced_at")
    isActive = serializers.BooleanField(source="is_active")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = ConnectedAccount
        fields = [
            "id",
            "provider",
            "providerUserId",
            "displayName",
            "email",
            "tokenExpiresAt",
            "connectedAt",
            "lastSyncedAt",
            "isActive",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class GitHubRepositorySerializer(serializers.ModelSerializer):
    githubRepoId = serializers.IntegerField(source="github_repo_id")
    fullName = serializers.CharField(source="full_name")
    primaryLanguage = serializers.CharField(source="primary_language")
    stargazersCount = serializers.IntegerField(source="stargazers_count")
    htmlUrl = serializers.CharField(source="html_url")
    isSelected = serializers.BooleanField(source="is_selected")
    lastPushedAt = serializers.DateTimeField(source="last_pushed_at")
    syncedAt = serializers.DateTimeField(source="synced_at")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = GitHubRepository
        fields = [
            "id",
            "githubRepoId",
            "name",
            "fullName",
            "description",
            "primaryLanguage",
            "topics",
            "stargazersCount",
            "fork",
            "htmlUrl",
            "isSelected",
            "lastPushedAt",
            "syncedAt",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class IntegrationSyncRunSerializer(serializers.ModelSerializer):
    connectedAccountId = serializers.UUIDField(source="connected_account_id")
    syncType = serializers.CharField(source="sync_type")
    itemsSynced = serializers.IntegerField(source="items_synced")
    errorMessage = serializers.CharField(source="error_message")
    startedAt = serializers.DateTimeField(source="started_at")
    completedAt = serializers.DateTimeField(source="completed_at")
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = IntegrationSyncRun
        fields = [
            "id",
            "connectedAccountId",
            "syncType",
            "status",
            "itemsSynced",
            "errorMessage",
            "startedAt",
            "completedAt",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = fields


class OAuthConnectResponseSerializer(serializers.Serializer):
    authorizationUrl = serializers.CharField(source="authorization_url")
    state = serializers.CharField()
