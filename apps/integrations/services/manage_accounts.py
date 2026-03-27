import logging

from rest_framework.exceptions import NotFound

from apps.integrations.selectors.integration_queries import get_connected_account_by_id

logger = logging.getLogger(__name__)


def disconnect_account(*, user, account_id) -> None:
    """Soft-delete a connected account by marking it inactive."""
    account = get_connected_account_by_id(user=user, account_id=account_id)
    if not account:
        raise NotFound("Connected account not found.")

    account.is_active = False
    account.access_token_encrypted = None
    account.refresh_token_encrypted = None
    account.save(update_fields=[
        "is_active",
        "access_token_encrypted",
        "refresh_token_encrypted",
        "updated_at",
    ])
    logger.info("Disconnected account %s for user %s", account_id, user.id)
