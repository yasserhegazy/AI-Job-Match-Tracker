import logging

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.common.enums import GenerationStatus
from apps.generation.models import CoverLetter, GeneratedArtifactRun
from apps.jobs.models import JobPosting
from apps.matching.models import JobAnalysis

logger = logging.getLogger(__name__)


def initiate_cover_letter_generation(
    *, user, job_posting_id, tone="professional", job_analysis_id=None
) -> CoverLetter:
    """Validate inputs, create a pending CoverLetter, and dispatch the task."""

    try:
        job_posting = user.job_postings.get(pk=job_posting_id)
    except JobPosting.DoesNotExist:
        raise ValidationError({"jobPostingId": "Job posting not found."})

    job_analysis = None
    if job_analysis_id:
        try:
            job_analysis = JobAnalysis.objects.get(
                pk=job_analysis_id, user=user
            )
        except JobAnalysis.DoesNotExist:
            raise ValidationError({"analysisId": "Job analysis not found."})

    letter = CoverLetter.objects.create(
        job_posting=job_posting,
        user=user,
        job_analysis=job_analysis,
        tone=tone,
        status=GenerationStatus.PENDING,
    )

    from apps.generation.tasks.generate_cover_letter_task import (
        generate_cover_letter_task,
    )

    generate_cover_letter_task.delay(str(letter.id))

    logger.info(
        "Cover letter generation initiated: letter=%s user=%s job=%s tone=%s",
        letter.id,
        user.id,
        job_posting_id,
        tone,
    )
    return letter


def execute_cover_letter_generation(letter_id: str) -> CoverLetter:
    """Execute the AI-powered cover letter generation pipeline.

    Called by the Celery task. This is a placeholder that will be replaced
    by the AI engine integration.
    """
    letter = CoverLetter.objects.select_related(
        "job_posting", "user", "job_analysis"
    ).get(id=letter_id)

    letter.status = GenerationStatus.GENERATING
    letter.save(update_fields=["status", "updated_at"])

    run = GeneratedArtifactRun.objects.create(
        artifact_type="cover_letter",
        artifact_id=letter.id,
        status=GenerationStatus.GENERATING,
        started_at=timezone.now(),
    )

    try:
        # --- placeholder: generate content via AI engine ---
        # In a real implementation this would:
        # 1. Load the user's profile (skills, experiences, education, projects)
        # 2. Load the job posting details (title, company, requirements)
        # 3. Optionally load the job analysis results
        # 4. Call the AI engine to generate a personalised cover letter
        # 5. Store both plain-text and HTML versions

        letter.content = (
            f"Dear Hiring Manager,\n\n"
            f"I am writing to express my interest in the "
            f"{letter.job_posting.title} position at "
            f"{letter.job_posting.company_name}.\n\n"
            f"[AI-generated content placeholder]\n\n"
            f"Sincerely,\n{letter.user.full_name or letter.user.email}"
        )
        letter.content_html = f"<p>{letter.content.replace(chr(10), '</p><p>')}</p>"
        letter.model_name = "placeholder"
        letter.token_usage = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }
        letter.status = GenerationStatus.COMPLETED
        letter.save(
            update_fields=[
                "content",
                "content_html",
                "model_name",
                "token_usage",
                "status",
                "updated_at",
            ]
        )

        run.status = GenerationStatus.COMPLETED
        run.completed_at = timezone.now()
        run.model_name = letter.model_name
        run.prompt_tokens = 0
        run.completion_tokens = 0
        run.total_tokens = 0
        run.save(
            update_fields=[
                "status",
                "completed_at",
                "model_name",
                "prompt_tokens",
                "completion_tokens",
                "total_tokens",
                "updated_at",
            ]
        )

        logger.info("Cover letter generation completed: letter=%s", letter_id)
        return letter

    except Exception as exc:
        letter.status = GenerationStatus.FAILED
        letter.save(update_fields=["status", "updated_at"])

        run.status = GenerationStatus.FAILED
        run.error_message = str(exc)
        run.completed_at = timezone.now()
        run.save(
            update_fields=["status", "error_message", "completed_at", "updated_at"]
        )

        logger.error(
            "Cover letter generation failed: letter=%s error=%s", letter_id, exc
        )
        raise
