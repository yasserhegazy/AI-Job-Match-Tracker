import uuid
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.enums import GenerationStatus, SectionType
from apps.generation.models import CoverLetter, ResumeVersion, ResumeVersionSection
from apps.jobs.models import JobPosting
from apps.resumes.models import BaseResume

User = get_user_model()


def get_auth_client(user):
    client = APIClient()
    token = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client


@pytest.fixture
def user(db):
    return User.objects.create_user(email="api@example.com", password="password123")


@pytest.fixture
def client(user):
    return get_auth_client(user)


@pytest.fixture
def base_resume(user):
    return BaseResume.objects.create(
        user=user,
        profile=user.profile,
        title="My Resume",
        file_name="resume.pdf",
        file_path="resumes/resume.pdf",
        file_type="pdf",
        file_size_bytes=1024,
    )


@pytest.fixture
def job_posting(user):
    return JobPosting.objects.create(
        user=user,
        source_type="text",
        title="Backend Dev",
        company_name="TestCo",
    )


@pytest.fixture
def resume_version(user, base_resume, job_posting):
    version = ResumeVersion.objects.create(
        base_resume=base_resume,
        job_posting=job_posting,
        user=user,
        status=GenerationStatus.COMPLETED,
        version_label="v1",
    )
    ResumeVersionSection.objects.create(
        resume_version=version,
        section_type=SectionType.SUMMARY,
        original_content={"text": "Original"},
        tailored_content={"text": "Tailored"},
        sort_order=0,
    )
    return version


@pytest.fixture
def cover_letter(user, job_posting):
    return CoverLetter.objects.create(
        job_posting=job_posting,
        user=user,
        tone="professional",
        status=GenerationStatus.COMPLETED,
        content="Hello World",
        content_html="<p>Hello World</p>",
    )


# ---------------------------------------------------------------------------
# Resume Version API tests
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestResumeVersionListAPI:
    def test_list_versions(self, client, resume_version):
        response = client.get("/api/v1/resume-versions/")
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["versionLabel"] == "v1"

    def test_unauthenticated(self):
        client = APIClient()
        response = client.get("/api/v1/resume-versions/")
        assert response.status_code == 401


@pytest.mark.django_db
class TestJobResumeVersionCreateAPI:
    @patch("apps.generation.tasks.generate_resume_task.generate_resume_task")
    def test_create_version(self, mock_task, client, job_posting, base_resume):
        response = client.post(
            f"/api/v1/jobs/{job_posting.id}/resume-versions",
            {"baseResumeId": str(base_resume.id)},
            format="json",
        )
        assert response.status_code == 202
        assert response.data["status"] == "pending"
        assert response.data["baseResumeId"] == str(base_resume.id)
        mock_task.delay.assert_called_once()

    def test_invalid_resume_id(self, client, job_posting):
        response = client.post(
            f"/api/v1/jobs/{job_posting.id}/resume-versions",
            {"baseResumeId": str(uuid.uuid4())},
            format="json",
        )
        assert response.status_code == 400


@pytest.mark.django_db
class TestResumeVersionDetailAPI:
    def test_get_detail(self, client, resume_version):
        response = client.get(f"/api/v1/resume-versions/{resume_version.id}")
        assert response.status_code == 200
        assert response.data["versionLabel"] == "v1"
        assert len(response.data["sections"]) == 1

    def test_patch_label(self, client, resume_version):
        response = client.patch(
            f"/api/v1/resume-versions/{resume_version.id}",
            {"versionLabel": "Updated Label"},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["versionLabel"] == "Updated Label"

    def test_not_found(self, client):
        response = client.get(f"/api/v1/resume-versions/{uuid.uuid4()}")
        assert response.status_code == 404


@pytest.mark.django_db
class TestResumeVersionSectionsAPI:
    def test_list_sections(self, client, resume_version):
        response = client.get(
            f"/api/v1/resume-versions/{resume_version.id}/sections"
        )
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["sectionType"] == "summary"

    def test_edit_section(self, client, resume_version):
        section = resume_version.sections.first()
        response = client.patch(
            f"/api/v1/resume-versions/{resume_version.id}/sections/{section.id}",
            {"tailoredContent": {"text": "User edited content"}},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["tailoredContent"] == {"text": "User edited content"}
        assert response.data["userEdited"] is True


# ---------------------------------------------------------------------------
# Cover Letter API tests
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestCoverLetterListAPI:
    def test_list_letters(self, client, cover_letter):
        response = client.get("/api/v1/cover-letters/")
        assert response.status_code == 200
        assert len(response.data) == 1

    def test_unauthenticated(self):
        client = APIClient()
        response = client.get("/api/v1/cover-letters/")
        assert response.status_code == 401


@pytest.mark.django_db
class TestJobCoverLetterCreateAPI:
    @patch(
        "apps.generation.tasks.generate_cover_letter_task.generate_cover_letter_task"
    )
    def test_create_letter(self, mock_task, client, job_posting):
        response = client.post(
            f"/api/v1/jobs/{job_posting.id}/cover-letters",
            {"tone": "enthusiastic"},
            format="json",
        )
        assert response.status_code == 202
        assert response.data["status"] == "pending"
        assert response.data["tone"] == "enthusiastic"
        mock_task.delay.assert_called_once()

    def test_invalid_job(self, client):
        response = client.post(
            f"/api/v1/jobs/{uuid.uuid4()}/cover-letters",
            {"tone": "professional"},
            format="json",
        )
        assert response.status_code == 400


@pytest.mark.django_db
class TestCoverLetterDetailAPI:
    def test_get_detail(self, client, cover_letter):
        response = client.get(f"/api/v1/cover-letters/{cover_letter.id}")
        assert response.status_code == 200
        assert response.data["content"] == "Hello World"
        assert response.data["contentHtml"] == "<p>Hello World</p>"

    def test_patch_content(self, client, cover_letter):
        response = client.patch(
            f"/api/v1/cover-letters/{cover_letter.id}",
            {"content": "Updated letter"},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["content"] == "Updated letter"

    def test_delete_letter(self, client, cover_letter):
        response = client.delete(f"/api/v1/cover-letters/{cover_letter.id}")
        assert response.status_code == 204
        assert CoverLetter.objects.count() == 0

    def test_not_found(self, client):
        response = client.get(f"/api/v1/cover-letters/{uuid.uuid4()}")
        assert response.status_code == 404
