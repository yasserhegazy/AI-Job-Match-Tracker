import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    acks_late=True,
)
def generate_resume_task(self, version_id: str):
    """Celery task that executes resume generation.

    Delegates to the generation service for the actual work.
    Retries up to 2 times on transient failures before marking as failed.
    """
    from apps.generation.services.generate_resume import execute_resume_generation

    try:
        execute_resume_generation(version_id)
        logger.info("Resume generation task completed for version %s", version_id)
    except Exception as exc:
        logger.error(
            "Resume generation task failed for version %s (attempt %d/%d): %s",
            version_id,
            self.request.retries + 1,
            self.max_retries + 1,
            exc,
        )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc) from exc
