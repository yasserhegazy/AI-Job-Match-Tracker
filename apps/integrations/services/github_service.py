import logging
import secrets

from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.common.enums import OAuthProvider, SyncStatus, SyncType
from apps.integrations.models import ConnectedAccount, IntegrationSyncRun
from apps.integrations.providers.github_client import GitHubAPIClient
from apps.integrations.selectors.integration_queries import get_connected_account_by_provider

logger = logging.getLogger(__name__)


def connect_github(*, user) -> dict:
    """Initiate GitHub OAuth flow. Returns the authorization redirect URL."""
    state = secrets.token_urlsafe(32)
    authorization_url = GitHubAPIClient.get_authorization_url(state=state)
    return {"authorization_url": authorization_url, "state": state}


def handle_github_callback(*, user, code: str, state: str) -> ConnectedAccount:
    """Handle the GitHub OAuth callback — exchange code, fetch profile, upsert account."""
    token_data = GitHubAPIClient.exchange_code_for_token(code=code)
    access_token = token_data.get("access_token")
    if not access_token:
        raise ValidationError({"code": ["Failed to obtain access token from GitHub."]})

    client = GitHubAPIClient(access_token=access_token)
    gh_user = client.get_authenticated_user()

    # Determine primary email
    email = gh_user.get("email")
    if not email:
        emails = client.get_user_emails()
        primary = next((e for e in emails if e.get("primary")), None)
        email = primary["email"] if primary else None

    now = timezone.now()
    expires_in = token_data.get("expires_in")
    token_expires_at = None
    if expires_in:
        token_expires_at = now + timezone.timedelta(seconds=int(expires_in))

    account, _created = ConnectedAccount.objects.update_or_create(
        user=user,
        provider=OAuthProvider.GITHUB,
        defaults={
            "provider_user_id": str(gh_user["id"]),
            "display_name": gh_user.get("login", ""),
            "email": email,
            "access_token_encrypted": access_token,
            "refresh_token_encrypted": token_data.get("refresh_token"),
            "token_expires_at": token_expires_at,
            "scopes": token_data.get("scope", ""),
            "connected_at": now,
            "is_active": True,
        },
    )
    logger.info("GitHub account connected for user %s", user.id)
    return account


def sync_github_repos(*, user) -> IntegrationSyncRun:
    """Create a sync run and trigger the async Celery task for GitHub repo sync."""
    account = get_connected_account_by_provider(user=user, provider=OAuthProvider.GITHUB)
    if not account:
        raise NotFound("No active GitHub account connected.")

    sync_run = IntegrationSyncRun.objects.create(
        connected_account=account,
        sync_type=SyncType.REPOSITORIES,
        status=SyncStatus.PENDING,
    )

    from apps.integrations.tasks.sync_github_task import sync_github_repos_task

    sync_github_repos_task.delay(str(sync_run.id))
    logger.info("GitHub sync triggered for account %s, run %s", account.id, sync_run.id)
    return sync_run


def execute_github_repo_sync(sync_run_id: str) -> None:
    """Execute the actual GitHub repository sync (called by Celery task)."""
    sync_run = IntegrationSyncRun.objects.select_related("connected_account").get(pk=sync_run_id)
    sync_run.status = SyncStatus.IN_PROGRESS
    sync_run.started_at = timezone.now()
    sync_run.save(update_fields=["status", "started_at", "updated_at"])

    account = sync_run.connected_account
    client = GitHubAPIClient(access_token=account.access_token_encrypted)

    try:
        all_repos = []
        page = 1
        while True:
            repos = client.get_user_repos(per_page=100, page=page)
            if not repos:
                break
            all_repos.extend(repos)
            if len(repos) < 100:
                break
            page += 1

        from apps.integrations.models import GitHubRepository

        synced_at = timezone.now()
        for repo_data in all_repos:
            GitHubRepository.objects.update_or_create(
                connected_account=account,
                github_repo_id=repo_data["id"],
                defaults={
                    "name": repo_data.get("name", ""),
                    "full_name": repo_data.get("full_name", ""),
                    "description": repo_data.get("description"),
                    "primary_language": repo_data.get("language"),
                    "topics": repo_data.get("topics", []),
                    "stargazers_count": repo_data.get("stargazers_count", 0),
                    "fork": repo_data.get("fork", False),
                    "html_url": repo_data.get("html_url", ""),
                    "last_pushed_at": repo_data.get("pushed_at"),
                    "synced_at": synced_at,
                },
            )

        sync_run.status = SyncStatus.COMPLETED
        sync_run.items_synced = len(all_repos)
        sync_run.completed_at = timezone.now()
        sync_run.save(update_fields=["status", "items_synced", "completed_at", "updated_at"])

        account.last_synced_at = timezone.now()
        account.save(update_fields=["last_synced_at", "updated_at"])

        logger.info("GitHub sync completed: %d repos for account %s", len(all_repos), account.id)

    except Exception:
        sync_run.status = SyncStatus.FAILED
        sync_run.error_message = "GitHub repository sync failed."
        sync_run.completed_at = timezone.now()
        sync_run.save(update_fields=["status", "error_message", "completed_at", "updated_at"])
        raise
