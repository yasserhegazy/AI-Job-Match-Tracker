import pytest
from django.contrib.auth import get_user_model

from apps.common.enums import ParseStatus
from apps.jobs.models import (
    JobKeyword,
    JobParseRun,
    JobPosting,
    JobRequirement,
    JobSkill,
    SourceType,
)
from apps.profiles.models import Skill

User = get_user_model()


@pytest.mark.django_db
class TestJobPosting:
    def test_create_job_posting(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            raw_content="Senior Python Developer at Acme Corp",
            title="Senior Python Developer",
            company_name="Acme Corp",
        )
        assert job.title == "Senior Python Developer"
        assert job.company_name == "Acme Corp"
        assert job.source_type == SourceType.TEXT
        assert job.parsing_status == ParseStatus.PENDING
        assert job.is_archived is False
        assert job.id is not None

    def test_str_representation(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Engineer",
            company_name="Acme",
        )
        assert "Engineer" in str(job)
        assert "Acme" in str(job)

    def test_str_with_empty_fields(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.URL)
        assert "Untitled" in str(job)
        assert "Unknown" in str(job)

    def test_ordering(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        j1 = JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Older")
        j2 = JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Newer")
        jobs = list(user.job_postings.all())
        assert jobs[0] == j2  # newest first

    def test_cascade_on_user_delete(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Job")
        user.delete()
        assert JobPosting.objects.count() == 0


@pytest.mark.django_db
class TestJobParseRun:
    def _create_job(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        return JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Test Job",
            raw_content="Some content",
        )

    def test_create_parse_run(self):
        job = self._create_job()
        run = JobParseRun.objects.create(
            job_posting=job,
            parser_name="rules_v1",
            parser_version="1.0.0",
            status=ParseStatus.PENDING,
        )
        assert run.parser_name == "rules_v1"
        assert run.status == ParseStatus.PENDING
        assert run.raw_output is None
        assert run.parsed_data is None
        assert run.error_message == ""

    def test_defaults(self):
        job = self._create_job()
        run = JobParseRun.objects.create(job_posting=job)
        assert run.parser_name == "rules_v1"
        assert run.status == ParseStatus.PENDING

    def test_ordering(self):
        job = self._create_job()
        JobParseRun.objects.create(job_posting=job)
        run2 = JobParseRun.objects.create(job_posting=job)
        runs = list(job.parse_runs.all())
        assert runs[0] == run2  # newest first

    def test_cascade_on_job_delete(self):
        job = self._create_job()
        JobParseRun.objects.create(job_posting=job)
        job.delete()
        assert JobParseRun.objects.count() == 0

    def test_parsed_data_json_field(self):
        job = self._create_job()
        data = {"title": "Dev", "requirements": ["Python", "Django"]}
        run = JobParseRun.objects.create(
            job_posting=job,
            parsed_data=data,
            status=ParseStatus.COMPLETED,
        )
        run.refresh_from_db()
        assert run.parsed_data == data


@pytest.mark.django_db
class TestJobRequirement:
    def test_create_requirement(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT)
        req = JobRequirement.objects.create(
            job_posting=job,
            requirement_text="5+ years Python experience",
            category="must_have",
            sort_order=0,
        )
        assert req.requirement_text == "5+ years Python experience"
        assert req.category == "must_have"

    def test_ordering(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT)
        r1 = JobRequirement.objects.create(
            job_posting=job, requirement_text="Second", category="must_have", sort_order=1
        )
        r2 = JobRequirement.objects.create(
            job_posting=job, requirement_text="First", category="must_have", sort_order=0
        )
        reqs = list(job.requirements.all())
        assert reqs[0] == r2
        assert reqs[1] == r1

    def test_cascade_on_job_delete(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT)
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Req", category="must_have"
        )
        job.delete()
        assert JobRequirement.objects.count() == 0


@pytest.mark.django_db
class TestJobSkill:
    def test_create_job_skill(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT)
        skill = Skill.objects.create(slug="python", display_name="Python")
        js = JobSkill.objects.create(
            job_posting=job,
            skill=skill,
            is_required=True,
            mention_count=3,
        )
        assert js.is_required is True
        assert js.mention_count == 3

    def test_unique_together(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT)
        skill = Skill.objects.create(slug="python", display_name="Python")
        JobSkill.objects.create(job_posting=job, skill=skill)
        with pytest.raises(Exception):  # IntegrityError
            JobSkill.objects.create(job_posting=job, skill=skill)


@pytest.mark.django_db
class TestJobKeyword:
    def test_create_keyword(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT)
        kw = JobKeyword.objects.create(
            job_posting=job,
            keyword="microservices",
            frequency=5,
        )
        assert kw.keyword == "microservices"
        assert kw.frequency == 5

    def test_unique_together(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT)
        JobKeyword.objects.create(job_posting=job, keyword="python")
        with pytest.raises(Exception):  # IntegrityError
            JobKeyword.objects.create(job_posting=job, keyword="python")
