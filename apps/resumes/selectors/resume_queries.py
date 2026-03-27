from django.db.models import QuerySet

from apps.resumes.models import BaseResume, ResumeParseRun


def get_user_resumes(user, include_archived: bool = False) -> QuerySet[BaseResume]:
    qs = user.resumes.all()
    if not include_archived:
        qs = qs.filter(archived_at__isnull=True)
    return qs


def get_resume_by_id(user, resume_id) -> BaseResume | None:
    try:
        return user.resumes.get(pk=resume_id)
    except BaseResume.DoesNotExist:
        return None


def get_default_resume(user) -> BaseResume | None:
    return user.resumes.filter(is_default=True, archived_at__isnull=True).first()


def get_parse_runs(base_resume: BaseResume) -> QuerySet[ResumeParseRun]:
    """Get all parse runs for a resume, ordered by newest first."""
    return base_resume.parse_runs.all()


def get_parse_run_by_id(
    user, resume_id, parse_run_id
) -> ResumeParseRun | None:
    """Get a specific parse run, validating ownership through the resume."""
    try:
        resume = user.resumes.get(pk=resume_id)
        return resume.parse_runs.get(pk=parse_run_id)
    except (BaseResume.DoesNotExist, ResumeParseRun.DoesNotExist):
        return None


def get_latest_parse_run(base_resume: BaseResume) -> ResumeParseRun | None:
    """Get the most recent parse run for a resume."""
    return base_resume.parse_runs.first()
