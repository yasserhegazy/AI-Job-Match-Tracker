from django.db import transaction
from rest_framework.exceptions import NotFound

from apps.resumes.models import BaseResume


@transaction.atomic
def set_default_resume(user, resume_id) -> BaseResume:
    """Set a resume as default, unsetting the previous default."""
    try:
        resume = user.resumes.get(pk=resume_id, archived_at__isnull=True)
    except BaseResume.DoesNotExist:
        raise NotFound("Resume not found.")

    user.resumes.filter(is_default=True).update(is_default=False)
    resume.is_default = True
    resume.save()
    return resume
