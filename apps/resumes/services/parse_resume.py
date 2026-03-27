import logging

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.common.enums import ParseStatus
from apps.resumes.models import BaseResume, ResumeParseRun
from shared.parsing.docx import extract_text_from_docx
from shared.parsing.pdf import extract_text_from_pdf
from shared.parsing.resume_parser import parse_resume_text
from shared.parsing.text_cleaning import clean_extracted_text

logger = logging.getLogger(__name__)

PARSER_NAME = "rules_v1"
PARSER_VERSION = "1.0.0"


def initiate_parse(base_resume: BaseResume) -> ResumeParseRun:
    """Create a parse run and dispatch the async task.

    Validates the resume is eligible, creates a pending parse run,
    updates the resume's parsing_status, and dispatches the Celery task.
    """
    if base_resume.is_archived:
        raise ValidationError({"detail": "Cannot parse an archived resume."})

    # Prevent concurrent parses on the same resume
    has_active_parse = base_resume.parse_runs.filter(
        status__in=[ParseStatus.PENDING, ParseStatus.PROCESSING]
    ).exists()
    if has_active_parse:
        raise ValidationError(
            {"detail": "A parse is already in progress for this resume."},
            code="conflict",
        )

    parse_run = ResumeParseRun.objects.create(
        base_resume=base_resume,
        parser_name=PARSER_NAME,
        parser_version=PARSER_VERSION,
        status=ParseStatus.PENDING,
    )

    base_resume.parsing_status = ParseStatus.PROCESSING
    base_resume.save(update_fields=["parsing_status", "updated_at"])

    # Dispatch async task (import here to avoid circular imports)
    from apps.resumes.tasks.parse_resume_task import parse_resume_task

    parse_resume_task.delay(str(parse_run.id))

    return parse_run


def execute_parse(parse_run_id: str) -> ResumeParseRun:
    """Execute the actual parsing pipeline.

    Called by the Celery task. Extracts text, normalizes, parses into
    structured data, and updates the parse run and resume status.
    """
    parse_run = ResumeParseRun.objects.select_related("base_resume").get(
        id=parse_run_id
    )

    parse_run.status = ParseStatus.PROCESSING
    parse_run.started_at = timezone.now()
    parse_run.save(update_fields=["status", "started_at", "updated_at"])

    try:
        resume = parse_run.base_resume
        file_path = str(settings.MEDIA_ROOT / resume.file_path)

        # Step 1: Extract text based on file type
        file_type = resume.file_type.lower()
        if file_type in ("application/pdf", "pdf"):
            raw_text = extract_text_from_pdf(file_path)
        elif file_type in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
        ):
            raw_text = extract_text_from_docx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

        # Step 2: Clean extracted text
        cleaned_text = clean_extracted_text(raw_text)

        # Step 3: Store raw output
        parse_run.raw_output = {"text": cleaned_text}
        parse_run.save(update_fields=["raw_output", "updated_at"])

        # Step 4: Parse into structured data
        parsed_data = parse_resume_text(cleaned_text)

        # Step 5: Update parse run with results
        parse_run.parsed_data = parsed_data
        parse_run.status = ParseStatus.COMPLETED
        parse_run.completed_at = timezone.now()
        parse_run.save(
            update_fields=[
                "parsed_data",
                "status",
                "completed_at",
                "updated_at",
            ]
        )

        # Step 6: Update resume parsing status
        resume.parsing_status = ParseStatus.COMPLETED
        resume.save(update_fields=["parsing_status", "updated_at"])

        logger.info("Parse run %s completed successfully", parse_run_id)
        return parse_run

    except Exception as exc:
        parse_run.status = ParseStatus.FAILED
        parse_run.error_message = str(exc)
        parse_run.completed_at = timezone.now()
        parse_run.save(
            update_fields=[
                "status",
                "error_message",
                "completed_at",
                "updated_at",
            ]
        )

        parse_run.base_resume.parsing_status = ParseStatus.FAILED
        parse_run.base_resume.save(
            update_fields=["parsing_status", "updated_at"]
        )

        logger.error("Parse run %s failed: %s", parse_run_id, exc)
        raise
