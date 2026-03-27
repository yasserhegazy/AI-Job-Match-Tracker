import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    acks_late=True,
)
def sync_github_repos_task(self, sync_run_id: str):
    """Celery task that executes GitHub repository sync.

    Delegates to the GitHub service for the actual work.
    Retries up to 2 times on transient failures.
    """
    from apps.integrations.services.github_service import execute_github_repo_sync

    try:
        execute_github_repo_sync(sync_run_id)
        logger.info("GitHub sync task completed for run %s", sync_run_id)
    except Exception as exc:
        logger.error(
            "GitHub sync task failed for run %s (attempt %d/%d): %s",
            sync_run_id,
            self.request.retries + 1,
            self.max_retries + 1,
            exc,
        )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc) from exc
