import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    acks_late=True,
)
def sync_linkedin_profile_task(self, sync_run_id: str):
    """Celery task that executes LinkedIn profile sync.

    Delegates to the LinkedIn service for the actual work.
    Retries up to 2 times on transient failures.
    """
    from apps.integrations.services.linkedin_service import execute_linkedin_sync

    try:
        execute_linkedin_sync(sync_run_id)
        logger.info("LinkedIn sync task completed for run %s", sync_run_id)
    except Exception as exc:
        logger.error(
            "LinkedIn sync task failed for run %s (attempt %d/%d): %s",
            sync_run_id,
            self.request.retries + 1,
            self.max_retries + 1,
            exc,
        )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc) from exc
