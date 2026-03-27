import logging

from apps.jobs.models import JobPosting

logger = logging.getLogger(__name__)


def update_job(*, job_posting: JobPosting, **fields) -> JobPosting:
    """Update editable metadata fields on a job posting.

    Only updates fields that are explicitly provided.
    """
    update_fields = []
    for field_name, value in fields.items():
        if hasattr(job_posting, field_name):
            setattr(job_posting, field_name, value)
            update_fields.append(field_name)

    if update_fields:
        update_fields.append("updated_at")
        job_posting.save(update_fields=update_fields)
        logger.info("Updated job posting %s: %s", job_posting.id, update_fields)

    return job_posting


def archive_job(*, job_posting: JobPosting) -> JobPosting:
    """Soft-delete a job posting by setting is_archived=True."""
    job_posting.is_archived = True
    job_posting.save(update_fields=["is_archived", "updated_at"])
    logger.info("Archived job posting %s", job_posting.id)
    return job_posting
