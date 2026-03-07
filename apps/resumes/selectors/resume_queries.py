from django.db.models import QuerySet

from apps.resumes.models import BaseResume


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
