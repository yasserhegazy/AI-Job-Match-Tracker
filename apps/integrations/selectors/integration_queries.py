import logging
from typing import Optional

from django.db.models import QuerySet

from apps.integrations.models import (
    ConnectedAccount,
    GitHubRepository,
    IntegrationSyncRun,
)

logger = logging.getLogger(__name__)


def get_connected_accounts(*, user) -> QuerySet[ConnectedAccount]:
    """Return all active connected accounts for a user."""
    return ConnectedAccount.objects.filter(user=user, is_active=True)


def get_connected_account_by_id(*, user, account_id) -> Optional[ConnectedAccount]:
    """Return a single connected account by ID, scoped to the user."""
    try:
        return ConnectedAccount.objects.get(pk=account_id, user=user, is_active=True)
    except ConnectedAccount.DoesNotExist:
        return None


def get_connected_account_by_provider(*, user, provider: str) -> Optional[ConnectedAccount]:
    """Return the connected account for a specific provider."""
    try:
        return ConnectedAccount.objects.get(user=user, provider=provider, is_active=True)
    except ConnectedAccount.DoesNotExist:
        return None


def get_github_repos(*, connected_account: ConnectedAccount) -> QuerySet[GitHubRepository]:
    """Return all GitHub repositories for a connected account."""
    return GitHubRepository.objects.filter(connected_account=connected_account)


def get_github_repo_by_id(
    *,
    repo_id,
    connected_account: ConnectedAccount,
) -> Optional[GitHubRepository]:
    """Return a single GitHub repository by ID."""
    try:
        return GitHubRepository.objects.get(pk=repo_id, connected_account=connected_account)
    except GitHubRepository.DoesNotExist:
        return None


def get_sync_runs(*, connected_account: ConnectedAccount) -> QuerySet[IntegrationSyncRun]:
    """Return all sync runs for a connected account, newest first."""
    return IntegrationSyncRun.objects.filter(connected_account=connected_account)
