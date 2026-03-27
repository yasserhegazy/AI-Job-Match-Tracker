import logging

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.common.enums import GenerationStatus, SectionType
from apps.generation.models import (
    GeneratedArtifactRun,
    ResumeVersion,
    ResumeVersionSection,
)
from apps.jobs.models import JobPosting
from apps.resumes.models import BaseResume

logger = logging.getLogger(__name__)


def initiate_resume_generation(
    *, user, job_posting_id, base_resume_id
) -> ResumeVersion:
    """Validate inputs, create a pending ResumeVersion, and dispatch the task."""

    try:
        base_resume = user.resumes.get(pk=base_resume_id)
    except BaseResume.DoesNotExist:
        raise ValidationError({"baseResumeId": "Base resume not found."})

    try:
        job_posting = user.job_postings.get(pk=job_posting_id)
    except JobPosting.DoesNotExist:
        raise ValidationError({"jobPostingId": "Job posting not found."})

    if ResumeVersion.objects.filter(
        base_resume=base_resume, job_posting=job_posting
    ).exists():
        raise ValidationError(
            {"detail": "A resume version already exists for this resume/job pair."},
            code="conflict",
        )

    version = ResumeVersion.objects.create(
        base_resume=base_resume,
        job_posting=job_posting,
        user=user,
        status=GenerationStatus.PENDING,
    )

    from apps.generation.tasks.generate_resume_task import generate_resume_task

    generate_resume_task.delay(str(version.id))

    logger.info(
        "Resume generation initiated: version=%s user=%s job=%s",
        version.id,
        user.id,
        job_posting_id,
    )
    return version


def execute_resume_generation(version_id: str) -> ResumeVersion:
    """Execute the AI-powered resume tailoring pipeline.

    Called by the Celery task. This is a placeholder that will be replaced
    by the AI engine integration. Currently creates section stubs to
    demonstrate the data flow.
    """
    version = ResumeVersion.objects.select_related(
        "base_resume", "job_posting", "user"
    ).get(id=version_id)

    version.status = GenerationStatus.GENERATING
    version.save(update_fields=["status", "updated_at"])

    run = GeneratedArtifactRun.objects.create(
        artifact_type="resume_version",
        artifact_id=version.id,
        status=GenerationStatus.GENERATING,
        started_at=timezone.now(),
    )

    try:
        # --- placeholder: build section stubs from base resume content ---
        section_defaults = {
            SectionType.SUMMARY: 0,
            SectionType.EXPERIENCE: 1,
            SectionType.SKILLS: 2,
            SectionType.EDUCATION: 3,
            SectionType.PROJECTS: 4,
        }

        for section_type, sort_order in section_defaults.items():
            original = {}  # TODO: extract from base resume parsed data
            tailored = {}  # TODO: generate via AI engine

            ResumeVersionSection.objects.create(
                resume_version=version,
                section_type=section_type,
                original_content=original,
                tailored_content=tailored,
                is_modified=False,
                sort_order=sort_order,
            )

        # --- placeholder: AI scoring ---
        version.content = {"sections": list(section_defaults.keys())}
        version.ats_score = None  # TODO: compute via AI
        version.model_name = "placeholder"
        version.token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        version.status = GenerationStatus.COMPLETED
        version.save(
            update_fields=[
                "content",
                "ats_score",
                "model_name",
                "token_usage",
                "status",
                "updated_at",
            ]
        )

        run.status = GenerationStatus.COMPLETED
        run.completed_at = timezone.now()
        run.model_name = version.model_name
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

        logger.info("Resume generation completed: version=%s", version_id)
        return version

    except Exception as exc:
        version.status = GenerationStatus.FAILED
        version.save(update_fields=["status", "updated_at"])

        run.status = GenerationStatus.FAILED
        run.error_message = str(exc)
        run.completed_at = timezone.now()
        run.save(
            update_fields=["status", "error_message", "completed_at", "updated_at"]
        )

        logger.error("Resume generation failed: version=%s error=%s", version_id, exc)
        raise
