import logging

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.applications.models import ApplicationStatusHistory
from apps.applications.services.record_event import record_event
from apps.common.enums import ApplicationStatus, EventType

logger = logging.getLogger(__name__)

ALLOWED_TRANSITIONS = {
    ApplicationStatus.SAVED: [ApplicationStatus.APPLIED, ApplicationStatus.WITHDRAWN],
    ApplicationStatus.APPLIED: [
        ApplicationStatus.SCREENING,
        ApplicationStatus.INTERVIEWING,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    ],
    ApplicationStatus.SCREENING: [
        ApplicationStatus.INTERVIEWING,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    ],
    ApplicationStatus.INTERVIEWING: [
        ApplicationStatus.OFFER,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    ],
    ApplicationStatus.OFFER: [
        ApplicationStatus.ACCEPTED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    ],
}


def _update_status(application, new_status, changed_by="user"):
    """Validate and apply a status transition."""
    old_status = application.status

    if new_status not in ApplicationStatus.values:
        raise ValidationError(f"Invalid status: {new_status}")

    if old_status == new_status:
        return application

    allowed = ALLOWED_TRANSITIONS.get(old_status, [])
    if new_status not in allowed:
        raise ValidationError(
            f"Cannot transition from '{old_status}' to '{new_status}'. "
            f"Allowed transitions: {[s.value if hasattr(s, 'value') else s for s in allowed]}"
        )

    application.status = new_status

    if new_status == ApplicationStatus.APPLIED and not application.applied_at:
        application.applied_at = timezone.now()

    if new_status in (ApplicationStatus.ACCEPTED, ApplicationStatus.REJECTED):
        application.response_at = timezone.now()

    application.save()

    ApplicationStatusHistory.objects.create(
        application=application,
        from_status=old_status,
        to_status=new_status,
        changed_by=changed_by,
    )

    record_event(
        application=application,
        event_type=EventType.STATUS_CHANGE,
        description=f"Status changed from '{old_status}' to '{new_status}'",
        event_data={"from_status": old_status, "to_status": new_status},
    )

    logger.info(
        "Application status updated",
        extra={"application_id": str(application.id), "from": old_status, "to": new_status},
    )
    return application


@transaction.atomic
def update_application(application, validated_data):
    """Update application fields. Handles status transitions and document linking."""
    new_status = validated_data.get("status")
    if new_status:
        application = _update_status(application, new_status)

    if "nextStep" in validated_data:
        application.next_step = validated_data["nextStep"]

    if "resumeVersionId" in validated_data:
        resume_version_id = validated_data["resumeVersionId"]
        application.resume_version_id = resume_version_id
        if resume_version_id:
            record_event(
                application=application,
                event_type=EventType.DOCUMENT_ATTACHED,
                description="Resume version attached",
                event_data={"document_type": "resume_version", "document_id": str(resume_version_id)},
            )

    if "coverLetterId" in validated_data:
        cover_letter_id = validated_data["coverLetterId"]
        application.cover_letter_id = cover_letter_id
        if cover_letter_id:
            record_event(
                application=application,
                event_type=EventType.DOCUMENT_ATTACHED,
                description="Cover letter attached",
                event_data={"document_type": "cover_letter", "document_id": str(cover_letter_id)},
            )

    application.save()
    return application


def archive_application(application):
    """Soft-archive an application."""
    application.is_archived = True
    application.save()
    logger.info("Application archived", extra={"application_id": str(application.id)})
    return application
