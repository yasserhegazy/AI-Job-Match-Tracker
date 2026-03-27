import uuid
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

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


def get_auth_client(user):
    client = APIClient()
    token = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client


# --- Job List / Create ---


@pytest.mark.django_db
class TestJobListCreateAPI:
    def test_create_job_from_text(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/jobs/",
            {
                "sourceType": "text",
                "rawContent": "Senior Python Developer\nCompany: Acme\nLocation: Remote",
                "title": "Senior Python Developer",
                "companyName": "Acme Corp",
            },
            format="json",
        )
        assert response.status_code == 201
        assert response.data["title"] == "Senior Python Developer"
        assert response.data["companyName"] == "Acme Corp"
        assert response.data["sourceType"] == "text"

    @patch("apps.jobs.tasks.parse_job_task.parse_job_task")
    def test_create_job_from_url(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/jobs/",
            {
                "sourceType": "url",
                "sourceUrl": "https://example.com/job/123",
                "title": "Remote Engineer",
            },
            format="json",
        )
        assert response.status_code == 202
        assert response.data["sourceType"] == "url"
        mock_task.delay.assert_called_once()

    def test_create_text_job_missing_content(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/jobs/",
            {"sourceType": "text", "rawContent": ""},
            format="json",
        )
        assert response.status_code == 400

    def test_create_url_job_missing_url(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/jobs/",
            {"sourceType": "url", "sourceUrl": ""},
            format="json",
        )
        assert response.status_code == 400

    def test_list_jobs(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Job 1")
        JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Job 2")
        client = get_auth_client(user)
        response = client.get("/api/v1/jobs/")
        assert response.status_code == 200
        assert response.data["count"] == 2
        assert len(response.data["results"]) == 2

    def test_list_jobs_filter_archived(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Active")
        JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Archived", is_archived=True)
        client = get_auth_client(user)

        # Default: active only
        response = client.get("/api/v1/jobs/")
        assert response.data["count"] == 1
        assert response.data["results"][0]["title"] == "Active"

        # Archived only
        response = client.get("/api/v1/jobs/?status=archived")
        assert response.data["count"] == 1
        assert response.data["results"][0]["title"] == "Archived"

        # All
        response = client.get("/api/v1/jobs/?status=all")
        assert response.data["count"] == 2

    def test_list_jobs_search(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Python Developer", company_name="Acme")
        JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Java Developer", company_name="BigCo")
        client = get_auth_client(user)

        response = client.get("/api/v1/jobs/?q=Python")
        assert response.data["count"] == 1
        assert response.data["results"][0]["title"] == "Python Developer"

        response = client.get("/api/v1/jobs/?q=BigCo")
        assert response.data["count"] == 1

    def test_list_jobs_pagination(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        for i in range(5):
            JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title=f"Job {i}")
        client = get_auth_client(user)

        response = client.get("/api/v1/jobs/?page=1&pageSize=2")
        assert response.data["count"] == 5
        assert len(response.data["results"]) == 2
        assert response.data["page"] == 1
        assert response.data["pageSize"] == 2

    def test_list_jobs_unauthenticated(self):
        client = APIClient()
        response = client.get("/api/v1/jobs/")
        assert response.status_code == 401


# --- Job Detail ---


@pytest.mark.django_db
class TestJobDetailAPI:
    def test_get_job_detail(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="My Job",
            company_name="Acme",
            raw_content="Content here",
        )
        client = get_auth_client(user)
        response = client.get(f"/api/v1/jobs/{job.id}/")
        assert response.status_code == 200
        assert response.data["title"] == "My Job"
        assert response.data["rawContent"] == "Content here"

    def test_update_job(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Old Title",
        )
        client = get_auth_client(user)
        response = client.patch(
            f"/api/v1/jobs/{job.id}/",
            {"title": "New Title", "companyName": "New Co"},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["title"] == "New Title"
        assert response.data["companyName"] == "New Co"

    def test_archive_job(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Del")
        client = get_auth_client(user)
        response = client.delete(f"/api/v1/jobs/{job.id}/")
        assert response.status_code == 204

        job.refresh_from_db()
        assert job.is_archived is True

    def test_get_not_found(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/jobs/{uuid.uuid4()}/")
        assert response.status_code == 404

    def test_cannot_access_other_user_job(self):
        user1 = User.objects.create_user(email="u1@example.com", password="password123")
        user2 = User.objects.create_user(email="u2@example.com", password="password123")
        job = JobPosting.objects.create(user=user1, source_type=SourceType.TEXT, title="Private")
        client = get_auth_client(user2)
        response = client.get(f"/api/v1/jobs/{job.id}/")
        assert response.status_code == 404


# --- Parse ---


@pytest.mark.django_db
class TestJobParseAPI:
    @patch("apps.jobs.tasks.parse_job_task.parse_job_task")
    def test_trigger_parse_returns_202(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user,
            source_type=SourceType.TEXT,
            title="Job",
            raw_content="Content",
        )
        client = get_auth_client(user)

        response = client.post(f"/api/v1/jobs/{job.id}/parse/")
        assert response.status_code == 202
        assert response.data["status"] == "pending"
        assert response.data["parserName"] == "rules_v1"
        mock_task.delay.assert_called_once()

    @patch("apps.jobs.tasks.parse_job_task.parse_job_task")
    def test_trigger_parse_archived_job(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user, source_type=SourceType.TEXT, title="Job", is_archived=True
        )
        client = get_auth_client(user)
        response = client.post(f"/api/v1/jobs/{job.id}/parse/")
        assert response.status_code == 400
        mock_task.delay.assert_not_called()

    @patch("apps.jobs.tasks.parse_job_task.parse_job_task")
    def test_trigger_parse_concurrent(self, mock_task):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(
            user=user, source_type=SourceType.TEXT, title="Job"
        )
        JobParseRun.objects.create(job_posting=job, status=ParseStatus.PROCESSING)
        client = get_auth_client(user)
        response = client.post(f"/api/v1/jobs/{job.id}/parse/")
        assert response.status_code == 400

    def test_trigger_parse_not_found(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(f"/api/v1/jobs/{uuid.uuid4()}/parse/")
        assert response.status_code == 404


# --- Parse Runs ---


@pytest.mark.django_db
class TestJobParseRunsAPI:
    def test_list_parse_runs(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Job")
        JobParseRun.objects.create(job_posting=job, status=ParseStatus.COMPLETED)
        JobParseRun.objects.create(job_posting=job, status=ParseStatus.FAILED)
        client = get_auth_client(user)

        response = client.get(f"/api/v1/jobs/{job.id}/parse-runs/")
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_list_parse_runs_empty(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Job")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/jobs/{job.id}/parse-runs/")
        assert response.status_code == 200
        assert len(response.data) == 0

    def test_list_parse_runs_not_found(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/jobs/{uuid.uuid4()}/parse-runs/")
        assert response.status_code == 404


# --- Requirements ---


@pytest.mark.django_db
class TestJobRequirementsAPI:
    def test_list_requirements(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Job")
        JobRequirement.objects.create(
            job_posting=job, requirement_text="5+ years Python", category="must_have", sort_order=0
        )
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Django experience", category="nice_to_have", sort_order=1
        )
        client = get_auth_client(user)

        response = client.get(f"/api/v1/jobs/{job.id}/requirements/")
        assert response.status_code == 200
        assert len(response.data) == 2
        assert response.data[0]["requirementText"] == "5+ years Python"
        assert response.data[0]["category"] == "must_have"

    def test_list_requirements_not_found(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/jobs/{uuid.uuid4()}/requirements/")
        assert response.status_code == 404


# --- Skills ---


@pytest.mark.django_db
class TestJobSkillsAPI:
    def test_list_skills(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job = JobPosting.objects.create(user=user, source_type=SourceType.TEXT, title="Job")
        skill = Skill.objects.create(slug="python", display_name="Python", category="language")
        JobSkill.objects.create(
            job_posting=job, skill=skill, is_required=True, mention_count=3
        )
        client = get_auth_client(user)

        response = client.get(f"/api/v1/jobs/{job.id}/skills/")
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["skillName"] == "Python"
        assert response.data[0]["isRequired"] is True
        assert response.data[0]["mentionCount"] == 3

    def test_list_skills_not_found(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/jobs/{uuid.uuid4()}/skills/")
        assert response.status_code == 404
