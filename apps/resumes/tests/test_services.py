from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.common.enums import ParseStatus
from apps.profiles.models import ProfileEducation, ProfileExperience, ProfileProject, ProfileSkill, Skill
from apps.resumes.models import ResumeParseRun
from apps.resumes.services.archive_resume import archive_resume
from apps.resumes.services.confirm_parsed_data import confirm_parsed_data
from apps.resumes.services.parse_resume import initiate_parse
from apps.resumes.services.select_default_resume import set_default_resume
from apps.resumes.services.update_resume import update_resume_metadata
from apps.resumes.services.upload_resume import upload_resume

User = get_user_model()


def make_pdf(name="test.pdf", size=1024):
    return SimpleUploadedFile(name, b"%PDF-" + b"x" * size, content_type="application/pdf")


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
        big_file = SimpleUploadedFile("big.pdf", b"%PDF-" + b"x" * (11 * 1024 * 1024), content_type="application/pdf")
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


@pytest.mark.django_db
class TestInitiateParse:
    @patch("apps.resumes.tasks.parse_resume_task.parse_resume_task")
    def test_creates_parse_run_and_dispatches_task(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")

        parse_run = initiate_parse(resume)

        assert parse_run.status == ParseStatus.PENDING
        assert parse_run.parser_name == "rules_v1"
        resume.refresh_from_db()
        assert resume.parsing_status == ParseStatus.PROCESSING
        mock_task.delay.assert_called_once_with(str(parse_run.id))

    @patch("apps.resumes.tasks.parse_resume_task.parse_resume_task")
    def test_rejects_archived_resume(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        resume.archived_at = timezone.now()
        resume.save()

        with pytest.raises(ValidationError, match="archived"):
            initiate_parse(resume)

        mock_task.delay.assert_not_called()

    @patch("apps.resumes.tasks.parse_resume_task.parse_resume_task")
    def test_rejects_concurrent_parse(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")

        # Create an existing active parse run
        ResumeParseRun.objects.create(
            base_resume=resume,
            status=ParseStatus.PROCESSING,
        )

        with pytest.raises(ValidationError, match="already in progress"):
            initiate_parse(resume)


@pytest.mark.django_db
class TestConfirmParsedData:
    def _setup(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        parse_run = ResumeParseRun.objects.create(
            base_resume=resume,
            status=ParseStatus.COMPLETED,
            parsed_data={
                "summary": "Experienced developer",
                "skills": [{"name": "Python"}, {"name": "Django"}],
                "experiences": [
                    {
                        "company_name": "Acme Corp",
                        "title": "Engineer",
                        "start_date": "2020-01",
                        "end_date": "",
                        "is_current": True,
                        "description": "Built things",
                    }
                ],
                "education": [
                    {
                        "institution_name": "MIT",
                        "degree_name": "B.S. Computer Science",
                        "field_of_study": "Computer Science",
                        "start_date": "2016",
                        "end_date": "2020",
                    }
                ],
                "projects": [
                    {
                        "name": "My Project",
                        "description": "A cool project",
                        "repo_url": "https://github.com/test/project",
                    }
                ],
            },
        )
        return user, resume, parse_run

    def test_creates_profile_records(self):
        user, resume, parse_run = self._setup()

        applied = confirm_parsed_data(
            user=user,
            parse_run=parse_run,
            edited_data=parse_run.parsed_data,
            update_summary=True,
        )

        assert applied["skills"] == 2
        assert applied["experiences"] == 1
        assert applied["education"] == 1
        assert applied["projects"] == 1
        assert applied["summary"] is True

        # Verify profile was updated
        user.profile.refresh_from_db()
        assert user.profile.summary == "Experienced developer"

        # Verify records created with source="resume"
        assert ProfileSkill.objects.filter(profile=user.profile, source="resume").count() == 2
        assert ProfileExperience.objects.filter(profile=user.profile, source="resume").count() == 1
        assert ProfileEducation.objects.filter(profile=user.profile, source="resume").count() == 1
        assert ProfileProject.objects.filter(profile=user.profile, source="resume").count() == 1

    def test_preserves_manual_data(self):
        user, resume, parse_run = self._setup()

        # Create manual profile data first
        skill = Skill.objects.create(slug="javascript", display_name="JavaScript")
        ProfileSkill.objects.create(profile=user.profile, skill=skill, source="manual")
        ProfileExperience.objects.create(
            profile=user.profile,
            company_name="Manual Corp",
            title="Dev",
            source="manual",
        )

        confirm_parsed_data(
            user=user,
            parse_run=parse_run,
            edited_data=parse_run.parsed_data,
        )

        # Manual data should still exist
        assert ProfileSkill.objects.filter(profile=user.profile, source="manual").count() == 1
        assert ProfileExperience.objects.filter(profile=user.profile, source="manual").count() == 1

        # Resume data also exists
        assert ProfileSkill.objects.filter(profile=user.profile, source="resume").count() == 2
        assert ProfileExperience.objects.filter(profile=user.profile, source="resume").count() == 1

    def test_replaces_previous_resume_data(self):
        user, resume, parse_run = self._setup()

        # First confirmation
        confirm_parsed_data(user=user, parse_run=parse_run, edited_data=parse_run.parsed_data)
        assert ProfileSkill.objects.filter(profile=user.profile, source="resume").count() == 2

        # Second confirmation with different data
        new_data = {
            "skills": [{"name": "Go"}, {"name": "Rust"}, {"name": "Zig"}],
            "experiences": [],
            "education": [],
            "projects": [],
        }
        confirm_parsed_data(user=user, parse_run=parse_run, edited_data=new_data)

        # Old resume skills should be replaced
        resume_skills = ProfileSkill.objects.filter(profile=user.profile, source="resume")
        assert resume_skills.count() == 3
        skill_names = {ps.skill.display_name for ps in resume_skills}
        assert skill_names == {"Go", "Rust", "Zig"}

    def test_summary_not_updated_without_flag(self):
        user, resume, parse_run = self._setup()
        user.profile.summary = "My manual summary"
        user.profile.save()

        confirm_parsed_data(
            user=user,
            parse_run=parse_run,
            edited_data=parse_run.parsed_data,
            update_summary=False,
        )

        user.profile.refresh_from_db()
        assert user.profile.summary == "My manual summary"

    def test_rejects_non_completed_parse_run(self):
        user = User.objects.create_user(email="test2@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        parse_run = ResumeParseRun.objects.create(
            base_resume=resume,
            status=ParseStatus.PROCESSING,
        )

        with pytest.raises(ValidationError, match="completed"):
            confirm_parsed_data(user=user, parse_run=parse_run, edited_data={})
