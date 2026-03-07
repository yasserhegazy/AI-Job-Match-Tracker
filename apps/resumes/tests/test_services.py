import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.exceptions import ValidationError, NotFound

from apps.resumes.models import BaseResume
from apps.resumes.services.archive_resume import archive_resume
from apps.resumes.services.select_default_resume import set_default_resume
from apps.resumes.services.update_resume import update_resume_metadata
from apps.resumes.services.upload_resume import upload_resume

User = get_user_model()


def make_pdf(name="test.pdf", size=1024):
    return SimpleUploadedFile(
        name, b"%PDF-" + b"x" * size, content_type="application/pdf"
    )


@pytest.mark.django_db
class TestUploadResume:
    def test_upload_first_resume_is_default(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "My Resume")
        assert resume.is_default is True
        assert resume.file_type == "pdf"

    def test_upload_second_resume_not_default(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        upload_resume(user, make_pdf("first.pdf"), "First")
        r2 = upload_resume(user, make_pdf("second.pdf"), "Second")
        assert r2.is_default is False

    def test_upload_invalid_type(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        bad_file = SimpleUploadedFile("test.txt", b"text content", content_type="text/plain")
        with pytest.raises(ValidationError):
            upload_resume(user, bad_file, "Bad")

    def test_upload_too_large(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        big_file = SimpleUploadedFile(
            "big.pdf", b"%PDF-" + b"x" * (11 * 1024 * 1024),
            content_type="application/pdf"
        )
        with pytest.raises(ValidationError):
            upload_resume(user, big_file, "Big")


@pytest.mark.django_db
class TestSetDefaultResume:
    def test_set_default(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        r1 = upload_resume(user, make_pdf("a.pdf"), "A")
        r2 = upload_resume(user, make_pdf("b.pdf"), "B")
        assert r1.is_default is True
        set_default_resume(user, r2.id)
        r1.refresh_from_db()
        r2.refresh_from_db()
        assert r1.is_default is False
        assert r2.is_default is True

    def test_set_default_nonexistent(self):
        import uuid
        user = User.objects.create_user(email="test@example.com", password="password123")
        with pytest.raises(NotFound):
            set_default_resume(user, uuid.uuid4())


@pytest.mark.django_db
class TestArchiveResume:
    def test_archive(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "R")
        assert resume.is_default is True
        archive_resume(resume)
        resume.refresh_from_db()
        assert resume.is_archived is True
        assert resume.is_default is False


@pytest.mark.django_db
class TestUpdateResumeMetadata:
    def test_update_title(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Old Title")
        updated = update_resume_metadata(resume, {"title": "New Title"})
        assert updated.title == "New Title"
