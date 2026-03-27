from django.utils import timezone

from apps.applications.models import ApplicationEvent


def record_event(application, event_type, description, event_data=None):
    """Record a timeline event for an application."""
    return ApplicationEvent.objects.create(
        application=application,
        event_type=event_type,
        description=description,
        event_data=event_data or {},
        occurred_at=timezone.now(),
    )
