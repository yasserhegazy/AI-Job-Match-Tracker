import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    acks_late=True,
)
def parse_job_task(self, parse_run_id: str):
    """Celery task that executes job posting parsing.

    Delegates to the parse service for the actual work.
    Retries up to 2 times on transient failures before marking as failed.
    """
    from apps.jobs.services.parse_job import execute_parse

    try:
        execute_parse(parse_run_id)
        logger.info("Job parse task completed for run %s", parse_run_id)
    except Exception as exc:
        logger.error(
            "Job parse task failed for run %s (attempt %d/%d): %s",
            parse_run_id,
            self.request.retries + 1,
            self.max_retries + 1,
            exc,
        )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc) from exc
        # Final failure — status already set to failed by execute_parse
