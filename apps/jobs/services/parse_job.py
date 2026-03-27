import logging
import re

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.common.enums import ParseStatus
from apps.jobs.models import JobParseRun, JobPosting, JobRequirement

logger = logging.getLogger(__name__)

PARSER_NAME = "rules_v1"
PARSER_VERSION = "1.0.0"


def initiate_parse(*, job_posting: JobPosting) -> JobParseRun:
    """Create a parse run and dispatch the async Celery task.

    Validates the job is eligible for parsing, creates a pending parse run,
    updates the posting's parsing_status, and dispatches the task.
    """
    if job_posting.is_archived:
        raise ValidationError({"detail": "Cannot parse an archived job posting."})

    has_active_parse = job_posting.parse_runs.filter(
        status__in=[ParseStatus.PENDING, ParseStatus.PROCESSING]
    ).exists()
    if has_active_parse:
        raise ValidationError(
            {"detail": "A parse is already in progress for this job posting."},
            code="conflict",
        )

    parse_run = JobParseRun.objects.create(
        job_posting=job_posting,
        parser_name=PARSER_NAME,
        parser_version=PARSER_VERSION,
        status=ParseStatus.PENDING,
    )

    job_posting.parsing_status = ParseStatus.PROCESSING
    job_posting.save(update_fields=["parsing_status", "updated_at"])

    from apps.jobs.tasks.parse_job_task import parse_job_task

    parse_job_task.delay(str(parse_run.id))

    return parse_run


def execute_parse(parse_run_id: str) -> JobParseRun:
    """Execute the actual job parsing pipeline.

    Called by the Celery task. Extracts structured data from raw content
    and updates the parse run and job posting status.
    """
    parse_run = JobParseRun.objects.select_related("job_posting").get(id=parse_run_id)

    parse_run.status = ParseStatus.PROCESSING
    parse_run.started_at = timezone.now()
    parse_run.save(update_fields=["status", "started_at", "updated_at"])

    try:
        job = parse_run.job_posting
        raw_text = job.raw_content or ""

        # Store raw output
        parse_run.raw_output = {"text": raw_text}
        parse_run.save(update_fields=["raw_output", "updated_at"])

        # Parse into structured data
        parsed_data = _parse_job_text(raw_text)

        # Apply extracted metadata to the job posting
        _apply_parsed_data(job, parsed_data)

        # Create requirement records
        _create_requirements(job, parsed_data.get("requirements", []))

        # Update parse run with results
        parse_run.parsed_data = parsed_data
        parse_run.status = ParseStatus.COMPLETED
        parse_run.completed_at = timezone.now()
        parse_run.save(
            update_fields=["parsed_data", "status", "completed_at", "updated_at"]
        )

        job.parsing_status = ParseStatus.COMPLETED
        job.save(update_fields=["parsing_status", "updated_at"])

        logger.info("Job parse run %s completed successfully", parse_run_id)
        return parse_run

    except Exception as exc:
        parse_run.status = ParseStatus.FAILED
        parse_run.error_message = str(exc)
        parse_run.completed_at = timezone.now()
        parse_run.save(
            update_fields=["status", "error_message", "completed_at", "updated_at"]
        )

        parse_run.job_posting.parsing_status = ParseStatus.FAILED
        parse_run.job_posting.save(update_fields=["parsing_status", "updated_at"])

        logger.error("Job parse run %s failed: %s", parse_run_id, exc)
        raise


def _parse_job_text(text: str) -> dict:
    """Parse job text into structured data using simple heuristics.

    This is a placeholder implementation. AI-powered parsing will replace
    this in a future sprint.
    """
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    result = {
        "title": "",
        "company_name": "",
        "location_text": "",
        "requirements": [],
        "responsibilities": [],
    }

    if lines:
        result["title"] = lines[0][:255]

    current_section = None
    for line in lines:
        lower = line.lower()

        # Detect section headers
        if any(kw in lower for kw in ["requirement", "qualif", "must have", "you need", "you have"]):
            current_section = "requirements"
            continue
        elif any(kw in lower for kw in ["responsibilit", "you will", "what you'll do", "duties"]):
            current_section = "responsibilities"
            continue
        elif any(kw in lower for kw in ["about us", "about the company", "who we are", "benefits", "perks"]):
            current_section = None
            continue

        # Extract metadata from header lines
        if "company" in lower and ":" in line:
            result["company_name"] = line.split(":", 1)[1].strip()[:255]
        elif "location" in lower and ":" in line:
            result["location_text"] = line.split(":", 1)[1].strip()[:255]

        # Collect items in current section
        if current_section and _is_list_item(line):
            cleaned = re.sub(r"^[\-•*·▪▸►]\s*", "", line).strip()
            if cleaned and len(cleaned) > 5:
                result[current_section].append(cleaned)

    return result


def _is_list_item(line: str) -> bool:
    """Check if a line looks like a list item."""
    return bool(re.match(r"^[\-•*·▪▸►]\s+", line)) or bool(re.match(r"^\d+[.)]\s+", line))


def _apply_parsed_data(job: JobPosting, parsed_data: dict) -> None:
    """Apply parsed metadata to the job posting if fields are empty."""
    updates = []
    if not job.title and parsed_data.get("title"):
        job.title = parsed_data["title"]
        updates.append("title")
    if not job.company_name and parsed_data.get("company_name"):
        job.company_name = parsed_data["company_name"]
        updates.append("company_name")
    if not job.location_text and parsed_data.get("location_text"):
        job.location_text = parsed_data["location_text"]
        updates.append("location_text")
    if updates:
        updates.append("updated_at")
        job.save(update_fields=updates)


def _create_requirements(job: JobPosting, requirements: list[str]) -> None:
    """Create JobRequirement records from parsed requirements."""
    # Clear existing requirements from previous parses
    job.requirements.all().delete()

    objs = [
        JobRequirement(
            job_posting=job,
            requirement_text=req,
            category="must_have",
            sort_order=idx,
        )
        for idx, req in enumerate(requirements)
    ]
    if objs:
        JobRequirement.objects.bulk_create(objs)
