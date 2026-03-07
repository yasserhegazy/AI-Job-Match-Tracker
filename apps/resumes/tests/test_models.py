import pytest
from django.contrib.auth import get_user_model

from apps.resumes.models import BaseResume

User = get_user_model()


@pytest.mark.django_db
class TestBaseResume:
    def test_create_resume(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = BaseResume.objects.create(
            user=user,
            profile=user.profile,
            title="My Resume",
            file_name="resume.pdf",
            file_path="/media/resumes/test/resume.pdf",
            file_type="application/pdf",
            file_size_bytes=1024,
            checksum="abc123",
        )
        assert resume.title == "My Resume"
        assert resume.is_default is False
        assert resume.parsing_status == "pending"

    def test_is_archived_property(self):
        from django.utils import timezone

        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = BaseResume.objects.create(
            user=user,
            profile=user.profile,
            title="R",
            file_name="r.pdf",
            file_path="/r.pdf",
            file_type="application/pdf",
            file_size_bytes=100,
            checksum="x",
        )
        assert resume.is_archived is False
        resume.archived_at = timezone.now()
        resume.save()
        assert resume.is_archived is True

    def test_cascade_on_user_delete(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        BaseResume.objects.create(
            user=user,
            profile=user.profile,
            title="R",
            file_name="r.pdf",
            file_path="/r.pdf",
            file_type="application/pdf",
            file_size_bytes=100,
            checksum="x",
        )
        user.delete()
        assert BaseResume.objects.count() == 0

    def test_ordering(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        BaseResume.objects.create(
            user=user,
            profile=user.profile,
            title="Older",
            file_name="r1.pdf",
            file_path="/r1.pdf",
            file_type="application/pdf",
            file_size_bytes=100,
            checksum="x1",
        )
        r2 = BaseResume.objects.create(
            user=user,
            profile=user.profile,
            title="Newer",
            file_name="r2.pdf",
            file_path="/r2.pdf",
            file_type="application/pdf",
            file_size_bytes=100,
            checksum="x2",
        )
        resumes = list(user.resumes.all())
        assert resumes[0] == r2  # newer first
