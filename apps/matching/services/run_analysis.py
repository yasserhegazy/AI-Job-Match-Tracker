import logging
from decimal import Decimal

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.common.enums import AnalysisStatus
from apps.matching.models import (
    JobAnalysis,
    JobAnalysisRun,
    JobAnalysisScoreComponent,
)
from apps.matching.services.evidence_mapper import (
    generate_gaps,
    generate_strengths,
    map_evidence,
)
from apps.matching.services.rule_based_scorer import RuleBasedScorer
from apps.resumes.models import BaseResume

logger = logging.getLogger(__name__)


def initiate_analysis(*, job_posting, base_resume_id, user, force_regenerate=False):
    """Create or return a job analysis and trigger the async Celery task.

    Returns a JobAnalysis in PENDING state. The actual scoring is performed
    asynchronously by execute_analysis via the Celery task.
    """
    try:
        base_resume = BaseResume.objects.get(pk=base_resume_id, user=user)
    except BaseResume.DoesNotExist:
        raise ValidationError({"baseResumeId": "Resume not found."})

    existing = JobAnalysis.objects.filter(
        job_posting=job_posting,
        base_resume=base_resume,
    ).first()

    if existing and not force_regenerate:
        if existing.status in (AnalysisStatus.PENDING, AnalysisStatus.PROCESSING):
            raise ValidationError(
                {"detail": "An analysis is already in progress."},
                code="conflict",
            )
        if existing.status == AnalysisStatus.COMPLETED:
            return existing

    if existing and force_regenerate:
        existing.status = AnalysisStatus.PENDING
        existing.overall_score = None
        existing.summary = ""
        existing.recommendations = None
        existing.model_name = ""
        existing.token_usage = None
        existing.save(update_fields=[
            "status", "overall_score", "summary", "recommendations",
            "model_name", "token_usage", "updated_at",
        ])
        # Clear previous run artefacts
        existing.runs.all().delete()
        existing.score_components.all().delete()
        existing.strengths.all().delete()
        existing.gaps.all().delete()
        existing.evidence.all().delete()
        analysis = existing
    else:
        analysis = JobAnalysis.objects.create(
            job_posting=job_posting,
            base_resume=base_resume,
            user=user,
            status=AnalysisStatus.PENDING,
        )

    from apps.matching.tasks.run_analysis_task import run_analysis_task

    run_analysis_task.delay(str(analysis.id))

    logger.info("Analysis %s initiated for job %s", analysis.id, job_posting.id)
    return analysis


def execute_analysis(analysis_id: str):
    """Execute the full analysis pipeline (called by Celery task).

    Orchestrates rule-based scoring, evidence mapping, and strength/gap
    generation. A semantic scoring step is stubbed for future AI integration.
    """
    analysis = (
        JobAnalysis.objects
        .select_related("job_posting", "base_resume", "base_resume__profile")
        .get(id=analysis_id)
    )

    analysis.status = AnalysisStatus.PROCESSING
    analysis.save(update_fields=["status", "updated_at"])

    profile = analysis.base_resume.profile
    job_posting = analysis.job_posting

    try:
        # --- Rule-based scoring run ---
        run = JobAnalysisRun.objects.create(
            job_analysis=analysis,
            run_type="rule_based",
            status=AnalysisStatus.PROCESSING,
            started_at=timezone.now(),
        )

        scorer = RuleBasedScorer(job_posting, profile)
        result = scorer.calculate_score()

        run.score = Decimal(str(result["overall_score"]))
        run.raw_output = result
        run.status = AnalysisStatus.COMPLETED
        run.completed_at = timezone.now()
        run.save(update_fields=[
            "score", "raw_output", "status", "completed_at", "updated_at",
        ])

        # --- Persist score components ---
        for name, score in result["components"].items():
            JobAnalysisScoreComponent.objects.create(
                job_analysis=analysis,
                component_name=name,
                score=Decimal(str(score)),
                weight=Decimal(str(RuleBasedScorer.WEIGHTS.get(name, 1.0))),
            )

        # --- Evidence mapping ---
        map_evidence(analysis, job_posting, profile)

        # --- Strengths & gaps ---
        generate_strengths(analysis, result, job_posting, profile)
        generate_gaps(analysis, result, job_posting, profile)

        # --- Semantic scoring placeholder ---
        # SemanticScorer integration will be added here when the AI engine
        # is available.  For now the overall score comes solely from the
        # rule-based run.

        # --- Finalise ---
        analysis.overall_score = Decimal(str(result["overall_score"]))
        analysis.status = AnalysisStatus.COMPLETED
        analysis.summary = f"Match score: {result['overall_score']:.1f}%"
        analysis.save(update_fields=[
            "overall_score", "status", "summary", "updated_at",
        ])

        logger.info("Analysis %s completed with score %.2f", analysis_id, result["overall_score"])
        return analysis

    except Exception as exc:
        analysis.status = AnalysisStatus.FAILED
        analysis.save(update_fields=["status", "updated_at"])

        if "run" in locals():
            run.status = AnalysisStatus.FAILED
            run.error_message = str(exc)
            run.completed_at = timezone.now()
            run.save(update_fields=[
                "status", "error_message", "completed_at", "updated_at",
            ])

        logger.exception("Analysis %s failed: %s", analysis_id, exc)
        raise
