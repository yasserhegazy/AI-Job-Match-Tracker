import logging
import re

from apps.common.enums import ParseStatus
from apps.jobs.models import JobPosting, SourceType

logger = logging.getLogger(__name__)


def create_job_from_text(
    *,
    user,
    raw_content: str,
    title: str = "",
    company_name: str = "",
) -> JobPosting:
    """Create a job posting from pasted text and parse it synchronously.

    The raw text content is cleaned, and basic metadata is extracted
    using simple heuristics. Full AI-powered parsing comes later.
    """
    cleaned = _clean_text(raw_content)
    extracted = _extract_basic_metadata(cleaned)

    job = JobPosting.objects.create(
        user=user,
        source_type=SourceType.TEXT,
        raw_content=raw_content,
        title=title or extracted.get("title", ""),
        company_name=company_name or extracted.get("company_name", ""),
        location_text=extracted.get("location_text", ""),
        description_clean=cleaned,
        parsing_status=ParseStatus.COMPLETED,
    )

    logger.info("Created job posting %s from text for user %s", job.id, user.id)
    return job


def create_job_from_url(
    *,
    user,
    source_url: str,
    title: str = "",
    company_name: str = "",
) -> JobPosting:
    """Create a job posting from a URL and dispatch async parsing.

    The job is created in pending state and a Celery task is dispatched
    to scrape and parse the URL content.
    """
    job = JobPosting.objects.create(
        user=user,
        source_type=SourceType.URL,
        source_url=source_url,
        title=title,
        company_name=company_name,
        parsing_status=ParseStatus.PENDING,
    )

    from apps.jobs.services.parse_job import initiate_parse

    initiate_parse(job_posting=job)

    logger.info("Created job posting %s from URL for user %s", job.id, user.id)
    return job


def _clean_text(text: str) -> str:
    """Remove excessive whitespace and normalize line breaks."""
    text = text.strip()
    text = re.sub(r"\r\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text


def _extract_basic_metadata(text: str) -> dict:
    """Extract basic job metadata using simple heuristics.

    This is a placeholder for more sophisticated AI-powered extraction.
    """
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    result = {}

    # First non-empty line is often the title
    if lines:
        result["title"] = lines[0][:255]

    # Look for common patterns
    for line in lines[:15]:
        lower = line.lower()
        if "company" in lower and ":" in line:
            result["company_name"] = line.split(":", 1)[1].strip()[:255]
        elif "location" in lower and ":" in line:
            result["location_text"] = line.split(":", 1)[1].strip()[:255]

    return result
