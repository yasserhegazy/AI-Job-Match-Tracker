import logging
import secrets

from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.common.enums import OAuthProvider, SyncStatus, SyncType
from apps.integrations.models import ConnectedAccount, IntegrationSyncRun, LinkedInProfileSnapshot
from apps.integrations.providers.linkedin_client import LinkedInAPIClient
from apps.integrations.selectors.integration_queries import get_connected_account_by_provider

logger = logging.getLogger(__name__)


def connect_linkedin(*, user) -> dict:
    """Initiate LinkedIn OAuth flow. Returns the authorization redirect URL."""
    state = secrets.token_urlsafe(32)
    authorization_url = LinkedInAPIClient.get_authorization_url(state=state)
    return {"authorization_url": authorization_url, "state": state}


def handle_linkedin_callback(*, user, code: str, state: str) -> ConnectedAccount:
    """Handle the LinkedIn OAuth callback — exchange code, fetch profile, upsert account."""
    token_data = LinkedInAPIClient.exchange_code_for_token(code=code)
    access_token = token_data.get("access_token")
    if not access_token:
        raise ValidationError({"code": ["Failed to obtain access token from LinkedIn."]})

    client = LinkedInAPIClient(access_token=access_token)
    profile = client.get_profile()

    now = timezone.now()
    expires_in = token_data.get("expires_in")
    token_expires_at = None
    if expires_in:
        token_expires_at = now + timezone.timedelta(seconds=int(expires_in))

    provider_user_id = profile.get("sub", profile.get("id", ""))
    display_name = profile.get("name", "")
    email = profile.get("email")

    account, _created = ConnectedAccount.objects.update_or_create(
        user=user,
        provider=OAuthProvider.LINKEDIN,
        defaults={
            "provider_user_id": str(provider_user_id),
            "display_name": display_name,
            "email": email,
            "access_token_encrypted": access_token,
            "refresh_token_encrypted": token_data.get("refresh_token"),
            "token_expires_at": token_expires_at,
            "scopes": token_data.get("scope", ""),
            "connected_at": now,
            "is_active": True,
        },
    )
    logger.info("LinkedIn account connected for user %s", user.id)
    return account


def sync_linkedin(*, user) -> IntegrationSyncRun:
    """Create a sync run and trigger the async Celery task for LinkedIn profile sync."""
    account = get_connected_account_by_provider(user=user, provider=OAuthProvider.LINKEDIN)
    if not account:
        raise NotFound("No active LinkedIn account connected.")

    sync_run = IntegrationSyncRun.objects.create(
        connected_account=account,
        sync_type=SyncType.PROFILE,
        status=SyncStatus.PENDING,
    )

    from apps.integrations.tasks.sync_linkedin_task import sync_linkedin_profile_task

    sync_linkedin_profile_task.delay(str(sync_run.id))
    logger.info("LinkedIn sync triggered for account %s, run %s", account.id, sync_run.id)
    return sync_run


def execute_linkedin_sync(sync_run_id: str) -> None:
    """Execute the actual LinkedIn profile sync (called by Celery task)."""
    sync_run = IntegrationSyncRun.objects.select_related("connected_account").get(pk=sync_run_id)
    sync_run.status = SyncStatus.IN_PROGRESS
    sync_run.started_at = timezone.now()
    sync_run.save(update_fields=["status", "started_at", "updated_at"])

    account = sync_run.connected_account
    client = LinkedInAPIClient(access_token=account.access_token_encrypted)

    try:
        profile = client.get_profile()

        LinkedInProfileSnapshot.objects.create(
            connected_account=account,
            raw_payload=profile,
            headline=profile.get("headline", ""),
            summary=profile.get("summary", ""),
            current_company=profile.get("current_company", ""),
            current_title=profile.get("current_title", ""),
            location_text=profile.get("location", {}).get("name", "") if isinstance(profile.get("location"), dict) else str(profile.get("location", "")),
            snapshot_at=timezone.now(),
        )

        sync_run.status = SyncStatus.COMPLETED
        sync_run.items_synced = 1
        sync_run.raw_payload = profile
        sync_run.completed_at = timezone.now()
        sync_run.save(update_fields=["status", "items_synced", "raw_payload", "completed_at", "updated_at"])

        account.last_synced_at = timezone.now()
        account.save(update_fields=["last_synced_at", "updated_at"])

        logger.info("LinkedIn sync completed for account %s", account.id)

    except Exception:
        sync_run.status = SyncStatus.FAILED
        sync_run.error_message = "LinkedIn profile sync failed."
        sync_run.completed_at = timezone.now()
        sync_run.save(update_fields=["status", "error_message", "completed_at", "updated_at"])
        raise
