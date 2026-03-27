from unittest.mock import MagicMock, patch

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.common.enums import OAuthProvider, SyncStatus, SyncType
from apps.integrations.models import (
    ConnectedAccount,
    GitHubRepository,
    IntegrationSyncRun,
    LinkedInProfileSnapshot,
)
from apps.integrations.services.github_service import (
    connect_github,
    execute_github_repo_sync,
    handle_github_callback,
    sync_github_repos,
)
from apps.integrations.services.linkedin_service import (
    connect_linkedin,
    execute_linkedin_sync,
    handle_linkedin_callback,
    sync_linkedin,
)
from apps.integrations.services.manage_accounts import disconnect_account

User = get_user_model()


@pytest.fixture
def user(db):
    return User.objects.create_user(email="svc-test@example.com", password="testpass123")


@pytest.fixture
def github_account(user):
    return ConnectedAccount.objects.create(
        user=user,
        provider=OAuthProvider.GITHUB,
        provider_user_id="12345",
        display_name="octocat",
        access_token_encrypted="gh_test_token",
        connected_at=timezone.now(),
    )


@pytest.fixture
def linkedin_account(user):
    return ConnectedAccount.objects.create(
        user=user,
        provider=OAuthProvider.LINKEDIN,
        provider_user_id="ln-67890",
        display_name="Jane Doe",
        access_token_encrypted="li_test_token",
        connected_at=timezone.now(),
    )


# ── GitHub Services ───────────────────────────────────


@pytest.mark.django_db
class TestConnectGitHub:
    def test_returns_authorization_url(self, user):
        result = connect_github(user=user)
        assert "authorization_url" in result
        assert "state" in result
        assert "github.com" in result["authorization_url"]


@pytest.mark.django_db
class TestHandleGitHubCallback:
    @patch("apps.integrations.services.github_service.GitHubAPIClient")
    def test_creates_connected_account(self, MockClient, user):
        MockClient.exchange_code_for_token.return_value = {
            "access_token": "gho_abc123",
            "scope": "read:user,repo",
        }
        mock_instance = MagicMock()
        mock_instance.get_authenticated_user.return_value = {
            "id": 42,
            "login": "testuser",
            "email": "test@github.com",
        }
        mock_instance.get_user_emails.return_value = []
        MockClient.return_value = mock_instance

        account = handle_github_callback(user=user, code="test_code", state="test_state")
        assert account.provider == OAuthProvider.GITHUB
        assert account.provider_user_id == "42"
        assert account.display_name == "testuser"
        assert account.is_active is True

    @patch("apps.integrations.services.github_service.GitHubAPIClient")
    def test_fetches_email_from_emails_endpoint(self, MockClient, user):
        MockClient.exchange_code_for_token.return_value = {"access_token": "gho_abc123"}
        mock_instance = MagicMock()
        mock_instance.get_authenticated_user.return_value = {
            "id": 42,
            "login": "nomail",
            "email": None,
        }
        mock_instance.get_user_emails.return_value = [
            {"email": "primary@github.com", "primary": True},
            {"email": "other@github.com", "primary": False},
        ]
        MockClient.return_value = mock_instance

        account = handle_github_callback(user=user, code="code", state="state")
        assert account.email == "primary@github.com"


@pytest.mark.django_db
class TestSyncGitHubRepos:
    def test_raises_not_found_without_account(self, user):
        from rest_framework.exceptions import NotFound

        with pytest.raises(NotFound):
            sync_github_repos(user=user)

    @patch("apps.integrations.services.github_service.sync_github_repos_task")
    def test_creates_sync_run_and_triggers_task(self, mock_task, github_account, user):
        mock_task.delay = MagicMock()
        sync_run = sync_github_repos(user=user)
        assert sync_run.sync_type == SyncType.REPOSITORIES
        assert sync_run.status == SyncStatus.PENDING
        mock_task.delay.assert_called_once_with(str(sync_run.id))


@pytest.mark.django_db
class TestExecuteGitHubRepoSync:
    @patch("apps.integrations.services.github_service.GitHubAPIClient")
    def test_syncs_repos_successfully(self, MockClient, github_account):
        sync_run = IntegrationSyncRun.objects.create(
            connected_account=github_account,
            sync_type=SyncType.REPOSITORIES,
        )
        mock_instance = MagicMock()
        mock_instance.get_user_repos.side_effect = [
            [
                {
                    "id": 1001,
                    "name": "repo1",
                    "full_name": "octocat/repo1",
                    "description": "My repo",
                    "language": "Python",
                    "topics": ["django"],
                    "stargazers_count": 10,
                    "fork": False,
                    "html_url": "https://github.com/octocat/repo1",
                    "pushed_at": "2024-01-01T00:00:00Z",
                },
            ],
            [],
        ]
        MockClient.return_value = mock_instance

        execute_github_repo_sync(str(sync_run.id))

        sync_run.refresh_from_db()
        assert sync_run.status == SyncStatus.COMPLETED
        assert sync_run.items_synced == 1
        assert GitHubRepository.objects.filter(connected_account=github_account).count() == 1

    @patch("apps.integrations.services.github_service.GitHubAPIClient")
    def test_marks_failed_on_error(self, MockClient, github_account):
        sync_run = IntegrationSyncRun.objects.create(
            connected_account=github_account,
            sync_type=SyncType.REPOSITORIES,
        )
        mock_instance = MagicMock()
        mock_instance.get_user_repos.side_effect = Exception("API Error")
        MockClient.return_value = mock_instance

        with pytest.raises(Exception, match="API Error"):
            execute_github_repo_sync(str(sync_run.id))

        sync_run.refresh_from_db()
        assert sync_run.status == SyncStatus.FAILED


# ── LinkedIn Services ─────────────────────────────────


@pytest.mark.django_db
class TestConnectLinkedIn:
    def test_returns_authorization_url(self, user):
        result = connect_linkedin(user=user)
        assert "authorization_url" in result
        assert "state" in result
        assert "linkedin.com" in result["authorization_url"]


@pytest.mark.django_db
class TestHandleLinkedInCallback:
    @patch("apps.integrations.services.linkedin_service.LinkedInAPIClient")
    def test_creates_connected_account(self, MockClient, user):
        MockClient.exchange_code_for_token.return_value = {
            "access_token": "li_abc123",
            "scope": "openid profile email",
        }
        mock_instance = MagicMock()
        mock_instance.get_profile.return_value = {
            "sub": "ln-42",
            "name": "Jane Doe",
            "email": "jane@linkedin.com",
        }
        MockClient.return_value = mock_instance

        account = handle_linkedin_callback(user=user, code="code", state="state")
        assert account.provider == OAuthProvider.LINKEDIN
        assert account.display_name == "Jane Doe"


@pytest.mark.django_db
class TestSyncLinkedIn:
    def test_raises_not_found_without_account(self, user):
        from rest_framework.exceptions import NotFound

        with pytest.raises(NotFound):
            sync_linkedin(user=user)

    @patch("apps.integrations.services.linkedin_service.sync_linkedin_profile_task")
    def test_creates_sync_run_and_triggers_task(self, mock_task, linkedin_account, user):
        mock_task.delay = MagicMock()
        sync_run = sync_linkedin(user=user)
        assert sync_run.sync_type == SyncType.PROFILE
        mock_task.delay.assert_called_once_with(str(sync_run.id))


@pytest.mark.django_db
class TestExecuteLinkedInSync:
    @patch("apps.integrations.services.linkedin_service.LinkedInAPIClient")
    def test_syncs_profile_successfully(self, MockClient, linkedin_account):
        sync_run = IntegrationSyncRun.objects.create(
            connected_account=linkedin_account,
            sync_type=SyncType.PROFILE,
        )
        mock_instance = MagicMock()
        mock_instance.get_profile.return_value = {
            "sub": "ln-67890",
            "name": "Jane Doe",
            "headline": "Senior Engineer",
            "current_company": "Acme",
        }
        MockClient.return_value = mock_instance

        execute_linkedin_sync(str(sync_run.id))

        sync_run.refresh_from_db()
        assert sync_run.status == SyncStatus.COMPLETED
        assert sync_run.items_synced == 1
        assert LinkedInProfileSnapshot.objects.filter(connected_account=linkedin_account).count() == 1


# ── Disconnect Account ────────────────────────────────


@pytest.mark.django_db
class TestDisconnectAccount:
    def test_soft_deletes_account(self, github_account, user):
        disconnect_account(user=user, account_id=github_account.id)
        github_account.refresh_from_db()
        assert github_account.is_active is False
        assert github_account.access_token_encrypted is None

    def test_raises_not_found_for_invalid_id(self, user):
        import uuid

        from rest_framework.exceptions import NotFound

        with pytest.raises(NotFound):
            disconnect_account(user=user, account_id=uuid.uuid4())
