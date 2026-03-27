import uuid

import pytest
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError

from apps.applications.models import Application, ApplicationEvent, ApplicationNote, ApplicationStatusHistory
from apps.applications.services.create_application import create_application
from apps.applications.services.manage_application import archive_application, update_application
from apps.applications.services.manage_notes import add_note, delete_note, update_note
from apps.common.enums import ApplicationStatus

User = get_user_model()


def _create_job_posting(title="Software Engineer", company="Acme Corp"):
    from django.contrib.auth import get_user_model

    from apps.jobs.models import JobPosting

    user = get_user_model().objects.create_user(
        email=f"jobowner-{uuid.uuid4().hex[:8]}@example.com", password="password123"
    )
    return JobPosting.objects.create(user=user, title=title, company_name=company, source_type="text")


@pytest.mark.django_db
class TestCreateApplication:
    def test_create_saved_application(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id, status="saved")
        assert application.status == ApplicationStatus.SAVED
        assert application.applied_at is None
        assert ApplicationEvent.objects.filter(application=application).count() == 1

    def test_create_applied_application(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id, status="applied")
        assert application.status == ApplicationStatus.APPLIED
        assert application.applied_at is not None

    def test_duplicate_application_raises(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        create_application(user=user, job_posting_id=job_posting.id)
        with pytest.raises(ValidationError, match="already applied"):
            create_application(user=user, job_posting_id=job_posting.id)

    def test_invalid_status_raises(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        with pytest.raises(ValidationError, match="Invalid status"):
            create_application(user=user, job_posting_id=job_posting.id, status="nonexistent")


@pytest.mark.django_db
class TestUpdateApplication:
    def _create(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        return create_application(user=user, job_posting_id=job_posting.id, status="saved")

    def test_valid_status_transition_saved_to_applied(self):
        application = self._create()
        updated = update_application(application, {"status": "applied"})
        assert updated.status == ApplicationStatus.APPLIED
        assert updated.applied_at is not None
        assert ApplicationStatusHistory.objects.filter(application=application).count() == 1

    def test_valid_transition_applied_to_interviewing(self):
        application = self._create()
        update_application(application, {"status": "applied"})
        updated = update_application(application, {"status": "interviewing"})
        assert updated.status == ApplicationStatus.INTERVIEWING

    def test_valid_transition_interviewing_to_offer(self):
        application = self._create()
        update_application(application, {"status": "applied"})
        update_application(application, {"status": "interviewing"})
        updated = update_application(application, {"status": "offer"})
        assert updated.status == ApplicationStatus.OFFER

    def test_valid_transition_offer_to_accepted(self):
        application = self._create()
        update_application(application, {"status": "applied"})
        update_application(application, {"status": "interviewing"})
        update_application(application, {"status": "offer"})
        updated = update_application(application, {"status": "accepted"})
        assert updated.status == ApplicationStatus.ACCEPTED
        assert updated.response_at is not None

    def test_valid_transition_offer_to_rejected(self):
        application = self._create()
        update_application(application, {"status": "applied"})
        update_application(application, {"status": "interviewing"})
        update_application(application, {"status": "offer"})
        updated = update_application(application, {"status": "rejected"})
        assert updated.status == ApplicationStatus.REJECTED
        assert updated.response_at is not None

    def test_invalid_transition_saved_to_interviewing(self):
        application = self._create()
        with pytest.raises(ValidationError, match="Cannot transition"):
            update_application(application, {"status": "interviewing"})

    def test_invalid_transition_applied_to_accepted(self):
        application = self._create()
        update_application(application, {"status": "applied"})
        with pytest.raises(ValidationError, match="Cannot transition"):
            update_application(application, {"status": "accepted"})

    def test_invalid_transition_saved_to_offer(self):
        application = self._create()
        with pytest.raises(ValidationError, match="Cannot transition"):
            update_application(application, {"status": "offer"})

    def test_withdrawn_from_any_active_status(self):
        for start_status, path in [
            ("saved", []),
            ("applied", ["applied"]),
            ("screening", ["applied", "screening"]),
            ("interviewing", ["applied", "interviewing"]),
            ("offer", ["applied", "interviewing", "offer"]),
        ]:
            user = User.objects.create_user(
                email=f"test-{start_status}@example.com", password="password123"
            )
            job_posting = _create_job_posting(title=f"Job {start_status}")
            application = create_application(user=user, job_posting_id=job_posting.id, status="saved")
            for s in path:
                update_application(application, {"status": s})
            updated = update_application(application, {"status": "withdrawn"})
            assert updated.status == ApplicationStatus.WITHDRAWN

    def test_same_status_is_noop(self):
        application = self._create()
        updated = update_application(application, {"status": "saved"})
        assert updated.status == ApplicationStatus.SAVED
        assert ApplicationStatusHistory.objects.filter(application=application).count() == 0

    def test_update_next_step(self):
        application = self._create()
        updated = update_application(application, {"nextStep": "Follow up next week"})
        assert updated.next_step == "Follow up next week"

    def test_attach_resume_version(self):
        from apps.jobs.models import JobPosting
        from apps.resumes.models import BaseResume
        from apps.generation.models import ResumeVersion

        application = self._create()
        user = application.user
        job_posting = application.job_posting
        resume = BaseResume.objects.create(
            user=user, profile=user.profile, title="R", file_name="r.pdf",
            file_path="/r.pdf", file_type="pdf", file_size_bytes=100, checksum="x",
        )
        rv = ResumeVersion.objects.create(base_resume=resume, job_posting=job_posting, user=user)
        updated = update_application(application, {"resumeVersionId": rv.id})
        assert updated.resume_version_id == rv.id
        assert ApplicationEvent.objects.filter(
            application=application, event_type="document_attached"
        ).exists()

    def test_attach_cover_letter(self):
        from apps.generation.models import CoverLetter

        application = self._create()
        user = application.user
        job_posting = application.job_posting
        cl = CoverLetter.objects.create(job_posting=job_posting, user=user)
        updated = update_application(application, {"coverLetterId": cl.id})
        assert updated.cover_letter_id == cl.id


@pytest.mark.django_db
class TestArchiveApplication:
    def test_archive(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id)
        archived = archive_application(application)
        assert archived.is_archived is True


@pytest.mark.django_db
class TestManageNotes:
    def _create_application(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        return create_application(user=user, job_posting_id=job_posting.id)

    def test_add_note(self):
        application = self._create_application()
        note = add_note(application, content="Interview went well", note_type="feedback")
        assert note.content == "Interview went well"
        assert note.note_type == "feedback"
        application.refresh_from_db()
        assert application.notes_count == 1

    def test_add_multiple_notes_increments_count(self):
        application = self._create_application()
        add_note(application, content="Note 1")
        add_note(application, content="Note 2")
        add_note(application, content="Note 3")
        application.refresh_from_db()
        assert application.notes_count == 3

    def test_add_note_creates_event(self):
        application = self._create_application()
        add_note(application, content="Test")
        assert ApplicationEvent.objects.filter(
            application=application, event_type="note_added"
        ).exists()

    def test_update_note(self):
        application = self._create_application()
        note = add_note(application, content="Original")
        updated = update_note(note, {"content": "Updated", "isPinned": True})
        assert updated.content == "Updated"
        assert updated.is_pinned is True

    def test_delete_note_decrements_count(self):
        application = self._create_application()
        note = add_note(application, content="To delete")
        application.refresh_from_db()
        assert application.notes_count == 1
        delete_note(note)
        application.refresh_from_db()
        assert application.notes_count == 0
        assert ApplicationNote.objects.filter(application=application).count() == 0
