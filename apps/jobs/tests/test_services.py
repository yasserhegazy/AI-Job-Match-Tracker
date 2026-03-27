from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError

from apps.common.enums import ParseStatus
from apps.jobs.models import JobParseRun, JobPosting, JobRequirement, SourceType
from apps.jobs.services.create_job import create_job_from_text, create_job_from_url
from apps.jobs.services.manage_job import archive_job, update_job
from apps.jobs.services.parse_job import execute_parse, initiate_parse

User = get_user_model()


@pytest.mark.django_db
class TestCreateJobFromText:
    def test_creates_job_with_raw_content(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = create_job_from_text(
            user=user,
            raw_content="Senior Python Developer\nCompany: Acme Corp\nLocation: Remote",
            title="",
            company_name="",
        )
        assert job.source_type == SourceType.TEXT
        assert job.parsing_status == ParseStatus.COMPLETED
        assert job.raw_content != ""
        assert job.description_clean != ""

    def test_uses_provided_title_over_extracted(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = create_job_from_text(
            user=user,
            raw_content="Extracted Title\nSome content",
            title="My Custom Title",
        )
        assert job.title == "My Custom Title"

    def test_extracts_metadata_from_text(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = create_job_from_text(
            user=user,
            raw_content="Software Engineer\nCompany: TechCo\nLocation: Berlin, Germany",
        )
        assert job.title == "Software Engineer"
        assert job.company_name == "TechCo"
        assert job.location_text == "Berlin, Germany"


@pytest.mark.django_db
class TestCreateJobFromUrl:
    @patch("apps.jobs.tasks.parse_job_task.parse_job_task")
    def test_creates_job_with_url(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = create_job_from_url(
            user=user,
            source_url="https://example.com/job/123",
            title="Remote Job",
        )
        assert job.source_type == SourceType.URL
        assert job.source_url == "https://example.com/job/123"
        assert job.title == "Remote Job"
        # Parse should be initiated
        mock_task.delay.assert_called_once()


@pytest.mark.django_db
class TestUpdateJob:
    def test_update_fields(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Old Title",
        )
        updated = update_job(
            job_posting=job,
            title="New Title",
            company_name="New Co",
        )
        assert updated.title == "New Title"
        assert updated.company_name == "New Co"

    def test_partial_update(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Original",
            company_name="Acme",
        )
        updated = update_job(job_posting=job, title="Changed")
        assert updated.title == "Changed"
        assert updated.company_name == "Acme"


@pytest.mark.django_db
class TestArchiveJob:
    def test_archive(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="To Archive",
        )
        assert job.is_archived is False
        archived = archive_job(job_posting=job)
        assert archived.is_archived is True
        job.refresh_from_db()
        assert job.is_archived is True


@pytest.mark.django_db
class TestInitiateParse:
    @patch("apps.jobs.tasks.parse_job_task.parse_job_task")
    def test_creates_parse_run_and_dispatches_task(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Job",
            raw_content="Some content",
        )
        parse_run = initiate_parse(job_posting=job)

        assert parse_run.status == ParseStatus.PENDING
        assert parse_run.parser_name == "rules_v1"
        job.refresh_from_db()
        assert job.parsing_status == ParseStatus.PROCESSING
        mock_task.delay.assert_called_once_with(str(parse_run.id))

    @patch("apps.jobs.tasks.parse_job_task.parse_job_task")
    def test_rejects_archived_job(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Archived",
            is_archived=True,
        )
        with pytest.raises(ValidationError, match="archived"):
            initiate_parse(job_posting=job)
        mock_task.delay.assert_not_called()

    @patch("apps.jobs.tasks.parse_job_task.parse_job_task")
    def test_rejects_concurrent_parse(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Job",
        )
        JobParseRun.objects.create(job_posting=job, status=ParseStatus.PROCESSING)

        with pytest.raises(ValidationError, match="already in progress"):
            initiate_parse(job_posting=job)


@pytest.mark.django_db
class TestExecuteParse:
    def test_parses_text_content(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            raw_content=(
                "Senior Python Developer\n"
                "Company: TechCo\n"
                "Location: Remote\n\n"
                "Requirements:\n"
                "- 5+ years of Python experience\n"
                "- Experience with Django or Flask\n"
                "- Strong problem solving skills\n"
            ),
        )
        parse_run = JobParseRun.objects.create(
            job_posting=job,
            status=ParseStatus.PENDING,
        )

        result = execute_parse(str(parse_run.id))

        assert result.status == ParseStatus.COMPLETED
        assert result.parsed_data is not None
        assert result.started_at is not None
        assert result.completed_at is not None

        job.refresh_from_db()
        assert job.parsing_status == ParseStatus.COMPLETED
        assert job.title == "Senior Python Developer"

        # Requirements should be created
        assert job.requirements.count() >= 1

    def test_handles_empty_content(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            raw_content="",
        )
        parse_run = JobParseRun.objects.create(
            job_posting=job,
            status=ParseStatus.PENDING,
        )

        result = execute_parse(str(parse_run.id))
        assert result.status == ParseStatus.COMPLETED

    def test_clears_previous_requirements(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            raw_content="Title\nRequirements:\n- Old requirement\n",
        )
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Old req", category="must_have"
        )
        assert job.requirements.count() == 1

        parse_run = JobParseRun.objects.create(
            job_posting=job,
            status=ParseStatus.PENDING,
        )
        execute_parse(str(parse_run.id))

        # Old requirement should be replaced
        for req in job.requirements.all():
            assert req.requirement_text != "Old req"
