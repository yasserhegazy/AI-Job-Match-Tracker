import uuid

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

from apps.applications.models import Application, ApplicationEvent, ApplicationNote, ApplicationStatusHistory
from apps.common.enums import ApplicationStatus, EventType, NoteType

User = get_user_model()


def _create_job_posting():
    """Create a minimal JobPosting for FK references."""
    from django.contrib.auth import get_user_model

    from apps.jobs.models import JobPosting

    user = get_user_model().objects.create_user(email="jobowner@example.com", password="password123")
    return JobPosting.objects.create(
        user=user,
        title="Software Engineer",
        company_name="Acme Corp",
        source_type="text",
    )


@pytest.mark.django_db
class TestApplication:
    def test_create_application(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(
            user=user,
            job_posting=job_posting,
            status=ApplicationStatus.SAVED,
        )
        assert application.status == ApplicationStatus.SAVED
        assert application.is_archived is False
        assert application.notes_count == 0
        assert application.applied_at is None
        assert application.next_step == ""

    def test_unique_user_job_posting(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        Application.objects.create(user=user, job_posting=job_posting)
        with pytest.raises(IntegrityError):
            Application.objects.create(user=user, job_posting=job_posting)

    def test_ordering(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        jp1 = _create_job_posting()
        from apps.jobs.models import JobPosting

        jp_owner = User.objects.create_user(email="jpowner2@example.com", password="password123")
        jp2 = JobPosting.objects.create(user=jp_owner, title="Backend Dev", company_name="Beta Inc", source_type="text")
        Application.objects.create(user=user, job_posting=jp1)
        a2 = Application.objects.create(user=user, job_posting=jp2)
        apps_list = list(user.applications.all())
        assert apps_list[0] == a2  # newest first

    def test_cascade_on_user_delete(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        Application.objects.create(user=user, job_posting=job_posting)
        user.delete()
        assert Application.objects.count() == 0

    def test_str_representation(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(user=user, job_posting=job_posting, status=ApplicationStatus.APPLIED)
        assert "applied" in str(application)


@pytest.mark.django_db
class TestApplicationStatusHistory:
    def test_create_history(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(user=user, job_posting=job_posting)
        history = ApplicationStatusHistory.objects.create(
            application=application,
            from_status=ApplicationStatus.SAVED,
            to_status=ApplicationStatus.APPLIED,
            changed_by="user",
        )
        assert history.from_status == ApplicationStatus.SAVED
        assert history.to_status == ApplicationStatus.APPLIED

    def test_cascade_on_application_delete(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(user=user, job_posting=job_posting)
        ApplicationStatusHistory.objects.create(
            application=application, from_status="saved", to_status="applied"
        )
        application.delete()
        assert ApplicationStatusHistory.objects.count() == 0


@pytest.mark.django_db
class TestApplicationNote:
    def test_create_note(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(user=user, job_posting=job_posting)
        note = ApplicationNote.objects.create(
            application=application,
            content="Great opportunity",
            note_type=NoteType.GENERAL,
        )
        assert note.content == "Great opportunity"
        assert note.is_pinned is False

    def test_cascade_on_application_delete(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(user=user, job_posting=job_posting)
        ApplicationNote.objects.create(application=application, content="Note")
        application.delete()
        assert ApplicationNote.objects.count() == 0


@pytest.mark.django_db
class TestApplicationEvent:
    def test_create_event(self):
        from django.utils import timezone

        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(user=user, job_posting=job_posting)
        event = ApplicationEvent.objects.create(
            application=application,
            event_type=EventType.STATUS_CHANGE,
            description="Status changed",
            event_data={"from": "saved", "to": "applied"},
            occurred_at=timezone.now(),
        )
        assert event.event_type == EventType.STATUS_CHANGE
        assert event.event_data["from"] == "saved"

    def test_event_data_json_field(self):
        from django.utils import timezone

        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(user=user, job_posting=job_posting)
        data = {"key": "value", "nested": {"a": 1}}
        event = ApplicationEvent.objects.create(
            application=application,
            event_type=EventType.REMINDER,
            description="Test",
            event_data=data,
            occurred_at=timezone.now(),
        )
        event.refresh_from_db()
        assert event.event_data == data

    def test_cascade_on_application_delete(self):
        from django.utils import timezone

        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = Application.objects.create(user=user, job_posting=job_posting)
        ApplicationEvent.objects.create(
            application=application,
            event_type=EventType.NOTE_ADDED,
            description="Note added",
            occurred_at=timezone.now(),
        )
        application.delete()
        assert ApplicationEvent.objects.count() == 0
