from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.enums import OAuthProvider, SyncStatus, SyncType
from apps.integrations.models import (
    ConnectedAccount,
    GitHubRepository,
    IntegrationSyncRun,
)

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(email="apitest@example.com", password="testpass123")


@pytest.fixture
def auth_client(api_client, user):
    tokens = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens.access_token}")
    return api_client


@pytest.fixture
def github_account(user):
    return ConnectedAccount.objects.create(
        user=user,
        provider=OAuthProvider.GITHUB,
        provider_user_id="12345",
        display_name="octocat",
        access_token_encrypted="gh_token",
        connected_at=timezone.now(),
    )


@pytest.fixture
def linkedin_account(user):
    return ConnectedAccount.objects.create(
        user=user,
        provider=OAuthProvider.LINKEDIN,
        provider_user_id="ln-67890",
        display_name="Jane Doe",
        access_token_encrypted="li_token",
        connected_at=timezone.now(),
    )


# ── GitHub Connect ────────────────────────────────────


@pytest.mark.django_db
class TestGitHubConnectAPI:
    def test_returns_authorization_url(self, auth_client):
        response = auth_client.post("/api/v1/integrations/github/connect")
        assert response.status_code == 200
        assert "authorizationUrl" in response.data
        assert "state" in response.data

    def test_unauthenticated(self, api_client):
        response = api_client.post("/api/v1/integrations/github/connect")
        assert response.status_code == 401


# ── GitHub Callback ───────────────────────────────────


@pytest.mark.django_db
class TestGitHubCallbackAPI:
    @patch("apps.integrations.services.github_service.GitHubAPIClient")
    def test_callback_success(self, MockClient, auth_client, user):
        MockClient.exchange_code_for_token.return_value = {"access_token": "gho_123"}
        mock_instance = MockClient.return_value
        mock_instance.get_authenticated_user.return_value = {
            "id": 42,
            "login": "testuser",
            "email": "test@github.com",
        }
        mock_instance.get_user_emails.return_value = []

        response = auth_client.get(
            "/api/v1/integrations/github/callback",
            {"code": "test_code", "state": "test_state"},
        )
        assert response.status_code == 200
        assert response.data["provider"] == "github"

    def test_callback_missing_params(self, auth_client):
        response = auth_client.get("/api/v1/integrations/github/callback")
        assert response.status_code == 400


# ── GitHub Sync ───────────────────────────────────────


@pytest.mark.django_db
class TestGitHubSyncAPI:
    @patch("apps.integrations.services.github_service.sync_github_repos_task")
    def test_sync_returns_202(self, mock_task, auth_client, github_account):
        mock_task.delay.return_value = None
        response = auth_client.post("/api/v1/integrations/github/sync")
        assert response.status_code == 202
        assert response.data["syncType"] == SyncType.REPOSITORIES
        assert response.data["status"] == SyncStatus.PENDING

    def test_sync_without_account(self, auth_client):
        response = auth_client.post("/api/v1/integrations/github/sync")
        assert response.status_code == 404


# ── GitHub Repositories ───────────────────────────────


@pytest.mark.django_db
class TestGitHubRepositoriesAPI:
    def test_list_repos(self, auth_client, github_account):
        GitHubRepository.objects.create(
            connected_account=github_account,
            github_repo_id=1001,
            name="repo1",
            full_name="octocat/repo1",
            html_url="https://github.com/octocat/repo1",
            synced_at=timezone.now(),
        )
        response = auth_client.get("/api/v1/integrations/github/repositories")
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["fullName"] == "octocat/repo1"

    def test_list_repos_empty(self, auth_client):
        response = auth_client.get("/api/v1/integrations/github/repositories")
        assert response.status_code == 200
        assert response.data == []

    def test_patch_repo_selection(self, auth_client, github_account):
        repo = GitHubRepository.objects.create(
            connected_account=github_account,
            github_repo_id=2002,
            name="repo2",
            full_name="octocat/repo2",
            html_url="https://github.com/octocat/repo2",
            synced_at=timezone.now(),
        )
        response = auth_client.patch(
            f"/api/v1/integrations/github/repositories/{repo.id}",
            {"isSelected": True},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["isSelected"] is True

    def test_patch_nonexistent_repo(self, auth_client, github_account):
        import uuid

        response = auth_client.patch(
            f"/api/v1/integrations/github/repositories/{uuid.uuid4()}",
            {"isSelected": True},
            format="json",
        )
        assert response.status_code == 404


# ── LinkedIn Connect ──────────────────────────────────


@pytest.mark.django_db
class TestLinkedInConnectAPI:
    def test_returns_authorization_url(self, auth_client):
        response = auth_client.post("/api/v1/integrations/linkedin/connect")
        assert response.status_code == 200
        assert "authorizationUrl" in response.data

    def test_unauthenticated(self, api_client):
        response = api_client.post("/api/v1/integrations/linkedin/connect")
        assert response.status_code == 401


# ── LinkedIn Callback ─────────────────────────────────


@pytest.mark.django_db
class TestLinkedInCallbackAPI:
    @patch("apps.integrations.services.linkedin_service.LinkedInAPIClient")
    def test_callback_success(self, MockClient, auth_client, user):
        MockClient.exchange_code_for_token.return_value = {"access_token": "li_123"}
        mock_instance = MockClient.return_value
        mock_instance.get_profile.return_value = {
            "sub": "ln-42",
            "name": "Jane Doe",
            "email": "jane@example.com",
        }

        response = auth_client.get(
            "/api/v1/integrations/linkedin/callback",
            {"code": "code", "state": "state"},
        )
        assert response.status_code == 200
        assert response.data["provider"] == "linkedin"


# ── LinkedIn Sync ─────────────────────────────────────


@pytest.mark.django_db
class TestLinkedInSyncAPI:
    @patch("apps.integrations.services.linkedin_service.sync_linkedin_profile_task")
    def test_sync_returns_202(self, mock_task, auth_client, linkedin_account):
        mock_task.delay.return_value = None
        response = auth_client.post("/api/v1/integrations/linkedin/sync")
        assert response.status_code == 202

    def test_sync_without_account(self, auth_client):
        response = auth_client.post("/api/v1/integrations/linkedin/sync")
        assert response.status_code == 404


# ── Connected Accounts List ───────────────────────────


@pytest.mark.django_db
class TestConnectedAccountListAPI:
    def test_list_accounts(self, auth_client, github_account, linkedin_account):
        response = auth_client.get("/api/v1/integrations/")
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_list_accounts_empty(self, auth_client):
        response = auth_client.get("/api/v1/integrations/")
        assert response.status_code == 200
        assert response.data == []

    def test_unauthenticated(self, api_client):
        response = api_client.get("/api/v1/integrations/")
        assert response.status_code == 401


# ── Disconnect Account ────────────────────────────────


@pytest.mark.django_db
class TestDisconnectAccountAPI:
    def test_disconnect_success(self, auth_client, github_account):
        response = auth_client.delete(f"/api/v1/integrations/{github_account.id}")
        assert response.status_code == 204
        github_account.refresh_from_db()
        assert github_account.is_active is False

    def test_disconnect_not_found(self, auth_client):
        import uuid

        response = auth_client.delete(f"/api/v1/integrations/{uuid.uuid4()}")
        assert response.status_code == 404


# ── Sync Runs ─────────────────────────────────────────


@pytest.mark.django_db
class TestSyncRunsAPI:
    def test_list_sync_runs(self, auth_client, github_account):
        IntegrationSyncRun.objects.create(
            connected_account=github_account,
            sync_type=SyncType.REPOSITORIES,
            status=SyncStatus.COMPLETED,
            items_synced=5,
        )
        response = auth_client.get(f"/api/v1/integrations/{github_account.id}/sync-runs")
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["syncType"] == SyncType.REPOSITORIES

    def test_sync_runs_not_found_account(self, auth_client):
        import uuid

        response = auth_client.get(f"/api/v1/integrations/{uuid.uuid4()}/sync-runs")
        assert response.status_code == 404
