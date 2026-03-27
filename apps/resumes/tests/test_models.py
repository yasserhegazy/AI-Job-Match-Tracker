import pytest
from django.contrib.auth import get_user_model

from apps.common.enums import ParseStatus
from apps.resumes.models import BaseResume, ResumeParseRun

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


@pytest.mark.django_db
class TestResumeParseRun:
    def _create_resume(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        return BaseResume.objects.create(
            user=user,
            profile=user.profile,
            title="Test Resume",
            file_name="resume.pdf",
            file_path="/resume.pdf",
            file_type="application/pdf",
            file_size_bytes=1024,
            checksum="abc",
        )

    def test_create_parse_run(self):
        resume = self._create_resume()
        parse_run = ResumeParseRun.objects.create(
            base_resume=resume,
            parser_name="rules_v1",
            parser_version="1.0.0",
            status=ParseStatus.PENDING,
        )
        assert parse_run.parser_name == "rules_v1"
        assert parse_run.status == ParseStatus.PENDING
        assert parse_run.raw_output is None
        assert parse_run.parsed_data is None
        assert parse_run.error_message == ""

    def test_parse_run_defaults(self):
        resume = self._create_resume()
        parse_run = ResumeParseRun.objects.create(base_resume=resume)
        assert parse_run.parser_name == "rules_v1"
        assert parse_run.status == ParseStatus.PENDING

    def test_parse_run_ordering(self):
        resume = self._create_resume()
        ResumeParseRun.objects.create(base_resume=resume, parser_name="rules_v1")
        run2 = ResumeParseRun.objects.create(base_resume=resume, parser_name="rules_v1")
        runs = list(resume.parse_runs.all())
        assert runs[0] == run2  # newest first

    def test_cascade_on_resume_delete(self):
        resume = self._create_resume()
        ResumeParseRun.objects.create(base_resume=resume, parser_name="rules_v1")
        resume.delete()
        assert ResumeParseRun.objects.count() == 0

    def test_parsed_data_json_field(self):
        resume = self._create_resume()
        data = {
            "summary": "Test",
            "skills": [{"name": "Python"}],
            "experiences": [],
            "education": [],
            "projects": [],
        }
        parse_run = ResumeParseRun.objects.create(
            base_resume=resume,
            parsed_data=data,
            status=ParseStatus.COMPLETED,
        )
        parse_run.refresh_from_db()
        assert parse_run.parsed_data == data
        assert parse_run.parsed_data["skills"][0]["name"] == "Python"

    def test_str_representation(self):
        resume = self._create_resume()
        parse_run = ResumeParseRun.objects.create(
            base_resume=resume,
            status=ParseStatus.COMPLETED,
        )
        assert "Test Resume" in str(parse_run)
        assert "completed" in str(parse_run)
