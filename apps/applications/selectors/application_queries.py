from django.db.models import Q, QuerySet

from apps.applications.models import Application, ApplicationEvent, ApplicationNote, ApplicationStatusHistory


def get_user_applications(
    user,
    status_filter: str = "",
    search_query: str = "",
    is_archived: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list, int]:
    """Return paginated, filtered applications for a user."""
    qs = user.applications.select_related("job_posting").filter(is_archived=is_archived)

    if status_filter:
        statuses = [s.strip() for s in status_filter.split(",") if s.strip()]
        qs = qs.filter(status__in=statuses)

    if search_query:
        qs = qs.filter(
            Q(job_posting__title__icontains=search_query) | Q(job_posting__company_name__icontains=search_query)
        )

    total_count = qs.count()

    offset = (page - 1) * page_size
    applications = list(qs[offset : offset + page_size])

    return applications, total_count


def get_application_detail(user, application_id) -> Application | None:
    """Get a single application by ID, scoped to the user."""
    try:
        return user.applications.get(pk=application_id)
    except Application.DoesNotExist:
        return None


def get_notes(application) -> QuerySet[ApplicationNote]:
    """Get all notes for an application."""
    return application.notes.all()


def get_note_by_id(application, note_id) -> ApplicationNote | None:
    """Get a single note by ID within an application."""
    try:
        return application.notes.get(pk=note_id)
    except ApplicationNote.DoesNotExist:
        return None


def get_events(application) -> QuerySet[ApplicationEvent]:
    """Get all timeline events for an application."""
    return application.events.all()


def get_history(application) -> QuerySet[ApplicationStatusHistory]:
    """Get status change history for an application."""
    return application.status_history.all()
