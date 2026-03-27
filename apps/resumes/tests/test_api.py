import uuid
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.enums import ParseStatus
from apps.resumes.models import ResumeParseRun
from apps.resumes.services.upload_resume import upload_resume

User = get_user_model()


def get_auth_client(user):
    client = APIClient()
    token = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client


def make_pdf(name="test.pdf", size=1024):
    return SimpleUploadedFile(name, b"%PDF-" + b"x" * size, content_type="application/pdf")


@pytest.mark.django_db
class TestResumeListCreateAPI:
    def test_upload_resume(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/resumes",
            {
                "file": make_pdf(),
                "title": "My Resume",
            },
            format="multipart",
        )
        assert response.status_code == 201
        assert response.data["title"] == "My Resume"
        assert response.data["isDefault"] is True

    def test_list_resumes(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        upload_resume(user, make_pdf("a.pdf"), "Resume A")
        upload_resume(user, make_pdf("b.pdf"), "Resume B")
        client = get_auth_client(user)
        response = client.get("/api/v1/resumes")
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_list_resumes_unauthenticated(self):
        client = APIClient()
        response = client.get("/api/v1/resumes")
        assert response.status_code == 401


@pytest.mark.django_db
class TestResumeDetailAPI:
    def test_get_resume(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Test Resume")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/resumes/{resume.id}")
        assert response.status_code == 200
        assert response.data["title"] == "Test Resume"

    def test_update_resume_title(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Old")
        client = get_auth_client(user)
        response = client.patch(f"/api/v1/resumes/{resume.id}", {"title": "New Title"}, format="json")
        assert response.status_code == 200
        assert response.data["title"] == "New Title"

    def test_archive_resume(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Test")
        client = get_auth_client(user)
        response = client.delete(f"/api/v1/resumes/{resume.id}")
        assert response.status_code == 204

    def test_cannot_access_other_user_resume(self):
        user1 = User.objects.create_user(email="u1@example.com", password="password123")
        user2 = User.objects.create_user(email="u2@example.com", password="password123")
        resume = upload_resume(user1, make_pdf(), "Private")
        client = get_auth_client(user2)
        response = client.get(f"/api/v1/resumes/{resume.id}")
        assert response.status_code == 404


@pytest.mark.django_db
class TestResumeDefaultAPI:
    def test_set_default(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        upload_resume(user, make_pdf("a.pdf"), "A")
        r2 = upload_resume(user, make_pdf("b.pdf"), "B")
        client = get_auth_client(user)
        response = client.post(f"/api/v1/resumes/{r2.id}/set-default")
        assert response.status_code == 200
        assert response.data["isDefault"] is True


@pytest.mark.django_db
class TestMeEndpointEnhancement:
    def test_me_returns_profile_completed(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.get("/api/v1/me")
        assert response.status_code == 200
        assert response.data["profileCompleted"] is False

    def test_me_returns_default_resume_id(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "R")
        client = get_auth_client(user)
        response = client.get("/api/v1/me")
        assert response.status_code == 200
        assert response.data["defaultResumeId"] == str(resume.id)


# --- Sprint 3: Parse API Tests ---


@pytest.mark.django_db
class TestResumeParseAPI:
    @patch("apps.resumes.tasks.parse_resume_task.parse_resume_task")
    def test_trigger_parse_returns_202(self, mock_task):
        user = User.objects.create_user(email="parse@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        client = get_auth_client(user)

        response = client.post(f"/api/v1/resumes/{resume.id}/parse")

        assert response.status_code == 202
        assert response.data["status"] == "pending"
        assert response.data["parserName"] == "rules_v1"
        mock_task.delay.assert_called_once()

    @patch("apps.resumes.tasks.parse_resume_task.parse_resume_task")
    def test_trigger_parse_on_archived_resume(self, mock_task):
        user = User.objects.create_user(email="parse@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        resume.archived_at = timezone.now()
        resume.save()
        client = get_auth_client(user)

        response = client.post(f"/api/v1/resumes/{resume.id}/parse")

        assert response.status_code == 400
        mock_task.delay.assert_not_called()

    def test_trigger_parse_not_found(self):
        user = User.objects.create_user(email="parse@example.com", password="password123")
        client = get_auth_client(user)

        response = client.post(f"/api/v1/resumes/{uuid.uuid4()}/parse")
        assert response.status_code == 404

    def test_trigger_parse_unauthenticated(self):
        client = APIClient()
        response = client.post(f"/api/v1/resumes/{uuid.uuid4()}/parse")
        assert response.status_code == 401

    @patch("apps.resumes.tasks.parse_resume_task.parse_resume_task")
    def test_trigger_parse_conflict_when_already_processing(self, mock_task):
        user = User.objects.create_user(email="parse@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        ResumeParseRun.objects.create(
            base_resume=resume,
            status=ParseStatus.PROCESSING,
        )
        client = get_auth_client(user)

        response = client.post(f"/api/v1/resumes/{resume.id}/parse")
        assert response.status_code == 400

    def test_cannot_parse_other_user_resume(self):
        user1 = User.objects.create_user(email="u1@example.com", password="password123")
        user2 = User.objects.create_user(email="u2@example.com", password="password123")
        resume = upload_resume(user1, make_pdf(), "Private")
        client = get_auth_client(user2)

        response = client.post(f"/api/v1/resumes/{resume.id}/parse")
        assert response.status_code == 404


@pytest.mark.django_db
class TestParseRunsListAPI:
    def test_list_parse_runs(self):
        user = User.objects.create_user(email="runs@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        ResumeParseRun.objects.create(base_resume=resume, status=ParseStatus.COMPLETED)
        ResumeParseRun.objects.create(base_resume=resume, status=ParseStatus.FAILED)
        client = get_auth_client(user)

        response = client.get(f"/api/v1/resumes/{resume.id}/parse-runs")

        assert response.status_code == 200
        assert len(response.data) == 2

    def test_list_parse_runs_empty(self):
        user = User.objects.create_user(email="runs@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        client = get_auth_client(user)

        response = client.get(f"/api/v1/resumes/{resume.id}/parse-runs")

        assert response.status_code == 200
        assert len(response.data) == 0

    def test_list_parse_runs_not_found(self):
        user = User.objects.create_user(email="runs@example.com", password="password123")
        client = get_auth_client(user)

        response = client.get(f"/api/v1/resumes/{uuid.uuid4()}/parse-runs")
        assert response.status_code == 404


@pytest.mark.django_db
class TestParseRunDetailAPI:
    def test_get_parse_run_detail(self):
        user = User.objects.create_user(email="detail@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        parsed_data = {"summary": "Test", "skills": [], "experiences": [], "education": [], "projects": []}
        parse_run = ResumeParseRun.objects.create(
            base_resume=resume,
            status=ParseStatus.COMPLETED,
            parsed_data=parsed_data,
        )
        client = get_auth_client(user)

        response = client.get(f"/api/v1/resumes/{resume.id}/parse-runs/{parse_run.id}")

        assert response.status_code == 200
        assert response.data["status"] == "completed"
        assert response.data["parsedData"] == parsed_data

    def test_get_parse_run_not_found(self):
        user = User.objects.create_user(email="detail@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        client = get_auth_client(user)

        response = client.get(f"/api/v1/resumes/{resume.id}/parse-runs/{uuid.uuid4()}")
        assert response.status_code == 404


@pytest.mark.django_db
class TestParseRunConfirmAPI:
    def _setup_completed_parse(self):
        user = User.objects.create_user(email="confirm@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        parse_run = ResumeParseRun.objects.create(
            base_resume=resume,
            status=ParseStatus.COMPLETED,
            parsed_data={
                "summary": "Engineer",
                "skills": [{"name": "Python"}],
                "experiences": [],
                "education": [],
                "projects": [],
            },
        )
        return user, resume, parse_run

    def test_confirm_parsed_data_success(self):
        user, resume, parse_run = self._setup_completed_parse()
        client = get_auth_client(user)

        response = client.post(
            f"/api/v1/resumes/{resume.id}/parse-runs/{parse_run.id}/confirm",
            {
                "parsedData": {
                    "summary": "Engineer",
                    "skills": [{"name": "Python"}],
                    "experiences": [],
                    "education": [],
                    "projects": [],
                },
                "updateSummary": True,
            },
            format="json",
        )

        assert response.status_code == 200
        assert response.data["applied"]["skills"] == 1
        assert response.data["applied"]["summary"] is True

    def test_confirm_with_invalid_data(self):
        user, resume, parse_run = self._setup_completed_parse()
        client = get_auth_client(user)

        response = client.post(
            f"/api/v1/resumes/{resume.id}/parse-runs/{parse_run.id}/confirm",
            {
                "parsedData": {
                    "skills": "not-a-list",
                },
            },
            format="json",
        )

        assert response.status_code == 400

    def test_confirm_non_completed_run(self):
        user = User.objects.create_user(email="confirm2@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        parse_run = ResumeParseRun.objects.create(
            base_resume=resume,
            status=ParseStatus.PROCESSING,
        )
        client = get_auth_client(user)

        response = client.post(
            f"/api/v1/resumes/{resume.id}/parse-runs/{parse_run.id}/confirm",
            {"parsedData": {"skills": []}},
            format="json",
        )

        assert response.status_code == 400

    def test_confirm_not_found(self):
        user = User.objects.create_user(email="confirm3@example.com", password="password123")
        resume = upload_resume(user, make_pdf(), "Resume")
        client = get_auth_client(user)

        response = client.post(
            f"/api/v1/resumes/{resume.id}/parse-runs/{uuid.uuid4()}/confirm",
            {"parsedData": {}},
            format="json",
        )

        assert response.status_code == 404
