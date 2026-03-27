import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    acks_late=True,
)
def generate_cover_letter_task(self, letter_id: str):
    """Celery task that executes cover letter generation.

    Delegates to the generation service for the actual work.
    Retries up to 2 times on transient failures before marking as failed.
    """
    from apps.generation.services.generate_cover_letter import (
        execute_cover_letter_generation,
    )

    try:
        execute_cover_letter_generation(letter_id)
        logger.info(
            "Cover letter generation task completed for letter %s", letter_id
        )
    except Exception as exc:
        logger.error(
            "Cover letter generation task failed for letter %s (attempt %d/%d): %s",
            letter_id,
            self.request.retries + 1,
            self.max_retries + 1,
            exc,
        )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc) from exc
