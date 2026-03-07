import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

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
