import logging

from django.db import models, transaction

from apps.applications.models import ApplicationNote
from apps.applications.services.record_event import record_event
from apps.common.enums import EventType, NoteType

logger = logging.getLogger(__name__)


@transaction.atomic
def add_note(application, content, note_type="general"):
    """Add a note to an application and update the denormalized count."""
    if note_type not in NoteType.values:
        note_type = NoteType.GENERAL

    note = ApplicationNote.objects.create(
        application=application,
        content=content,
        note_type=note_type,
    )

    application.notes_count = models.F("notes_count") + 1
    application.save(update_fields=["notes_count", "updated_at"])
    application.refresh_from_db(fields=["notes_count"])

    record_event(
        application=application,
        event_type=EventType.NOTE_ADDED,
        description=f"Note added ({note_type})",
        event_data={"note_id": str(note.id), "note_type": note_type},
    )

    logger.info("Note added", extra={"note_id": str(note.id), "application_id": str(application.id)})
    return note


def update_note(note, validated_data):
    """Update an existing note."""
    if "content" in validated_data:
        note.content = validated_data["content"]
    if "noteType" in validated_data:
        note.note_type = validated_data["noteType"]
    if "isPinned" in validated_data:
        note.is_pinned = validated_data["isPinned"]
    note.save()

    logger.info("Note updated", extra={"note_id": str(note.id)})
    return note


@transaction.atomic
def delete_note(note):
    """Delete a note and update the denormalized count."""
    application = note.application
    note.delete()

    application.notes_count = models.F("notes_count") - 1
    application.save(update_fields=["notes_count", "updated_at"])
    application.refresh_from_db(fields=["notes_count"])

    logger.info("Note deleted", extra={"application_id": str(application.id)})
