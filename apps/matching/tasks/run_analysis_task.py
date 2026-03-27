import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    acks_late=True,
)
def run_analysis_task(self, analysis_id: str):
    """Celery task that executes job-resume matching analysis.

    Delegates to the analysis service for the actual work.
    Retries up to 2 times on transient failures.
    """
    from apps.matching.services.run_analysis import execute_analysis

    try:
        execute_analysis(analysis_id)
        logger.info("Analysis task completed for %s", analysis_id)
    except Exception as exc:
        logger.error(
            "Analysis task failed for %s (attempt %d/%d): %s",
            analysis_id,
            self.request.retries + 1,
            self.max_retries + 1,
            exc,
        )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc) from exc
