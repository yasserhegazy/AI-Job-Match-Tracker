import logging

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.applications.models import Application
from apps.applications.services.record_event import record_event
from apps.common.enums import ApplicationStatus, EventType

logger = logging.getLogger(__name__)


@transaction.atomic
def create_application(user, job_posting_id, status="saved"):
    """Create a new application for a user and job posting."""
    if status not in ApplicationStatus.values:
        raise ValidationError(f"Invalid status: {status}")

    if Application.objects.filter(user=user, job_posting_id=job_posting_id).exists():
        raise ValidationError("You have already applied to this job posting.")

    applied_at = timezone.now() if status == ApplicationStatus.APPLIED else None

    application = Application.objects.create(
        user=user,
        job_posting_id=job_posting_id,
        status=status,
        applied_at=applied_at,
    )

    record_event(
        application=application,
        event_type=EventType.STATUS_CHANGE,
        description=f"Application created with status '{status}'",
        event_data={"from_status": "", "to_status": status},
    )

    logger.info("Application created", extra={"application_id": str(application.id), "user_id": str(user.id)})
    return application
