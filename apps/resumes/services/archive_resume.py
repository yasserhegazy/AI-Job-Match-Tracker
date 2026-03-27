from django.utils import timezone

from apps.resumes.models import BaseResume


def archive_resume(resume: BaseResume) -> BaseResume:
    """Soft-archive a resume."""
    resume.archived_at = timezone.now()
    if resume.is_default:
        resume.is_default = False
    resume.save()
    return resume
