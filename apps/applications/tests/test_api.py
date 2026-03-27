import uuid

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.applications.services.create_application import create_application
from apps.applications.services.manage_application import update_application
from apps.applications.services.manage_notes import add_note

User = get_user_model()


def get_auth_client(user):
    client = APIClient()
    token = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client


def _create_job_posting(title="Software Engineer", company="Acme Corp"):
    from django.contrib.auth import get_user_model

    from apps.jobs.models import JobPosting

    user = get_user_model().objects.create_user(
        email=f"jobowner-{uuid.uuid4().hex[:8]}@example.com", password="password123"
    )
    return JobPosting.objects.create(user=user, title=title, company_name=company, source_type="text")


@pytest.mark.django_db
class TestApplicationListCreateAPI:
    def test_create_application(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/applications/",
            {"jobPostingId": str(job_posting.id), "status": "saved"},
            format="json",
        )
        assert response.status_code == 201
        assert response.data["status"] == "saved"
        assert response.data["jobPostingId"] == str(job_posting.id)

    def test_list_applications(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        jp1 = _create_job_posting(title="Job 1")
        jp2 = _create_job_posting(title="Job 2")
        create_application(user=user, job_posting_id=jp1.id)
        create_application(user=user, job_posting_id=jp2.id)
        client = get_auth_client(user)
        response = client.get("/api/v1/applications/")
        assert response.status_code == 200
        assert response.data["count"] == 2
        assert len(response.data["results"]) == 2

    def test_list_filter_by_status(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        jp1 = _create_job_posting(title="Job 1")
        jp2 = _create_job_posting(title="Job 2")
        create_application(user=user, job_posting_id=jp1.id, status="saved")
        app2 = create_application(user=user, job_posting_id=jp2.id, status="saved")
        update_application(app2, {"status": "applied"})
        client = get_auth_client(user)
        response = client.get("/api/v1/applications/?status=applied")
        assert response.status_code == 200
        assert response.data["count"] == 1
        assert response.data["results"][0]["status"] == "applied"

    def test_list_unauthenticated(self):
        client = APIClient()
        response = client.get("/api/v1/applications/")
        assert response.status_code == 401

    def test_duplicate_application_returns_400(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        client = get_auth_client(user)
        client.post(
            "/api/v1/applications/",
            {"jobPostingId": str(job_posting.id)},
            format="json",
        )
        response = client.post(
            "/api/v1/applications/",
            {"jobPostingId": str(job_posting.id)},
            format="json",
        )
        assert response.status_code == 400


@pytest.mark.django_db
class TestApplicationDetailAPI:
    def test_get_application(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id)
        client = get_auth_client(user)
        response = client.get(f"/api/v1/applications/{application.id}")
        assert response.status_code == 200
        assert response.data["status"] == "saved"

    def test_update_application_status(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id)
        client = get_auth_client(user)
        response = client.patch(
            f"/api/v1/applications/{application.id}",
            {"status": "applied"},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["status"] == "applied"
        assert response.data["appliedAt"] is not None

    def test_invalid_status_transition_returns_400(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id)
        client = get_auth_client(user)
        response = client.patch(
            f"/api/v1/applications/{application.id}",
            {"status": "offer"},
            format="json",
        )
        assert response.status_code == 400

    def test_archive_application(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id)
        client = get_auth_client(user)
        response = client.delete(f"/api/v1/applications/{application.id}")
        assert response.status_code == 204

    def test_cannot_access_other_user_application(self):
        user1 = User.objects.create_user(email="u1@example.com", password="password123")
        user2 = User.objects.create_user(email="u2@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user1, job_posting_id=job_posting.id)
        client = get_auth_client(user2)
        response = client.get(f"/api/v1/applications/{application.id}")
        assert response.status_code == 404

    def test_not_found(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/applications/{uuid.uuid4()}")
        assert response.status_code == 404


@pytest.mark.django_db
class TestApplicationNoteAPI:
    def _setup(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id)
        return user, application

    def test_add_note(self):
        user, application = self._setup()
        client = get_auth_client(user)
        response = client.post(
            f"/api/v1/applications/{application.id}/notes",
            {"content": "Great opportunity!", "noteType": "general"},
            format="json",
        )
        assert response.status_code == 201
        assert response.data["content"] == "Great opportunity!"
        assert response.data["noteType"] == "general"

    def test_list_notes(self):
        user, application = self._setup()
        add_note(application, content="Note 1")
        add_note(application, content="Note 2")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/applications/{application.id}/notes")
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_update_note(self):
        user, application = self._setup()
        note = add_note(application, content="Original")
        client = get_auth_client(user)
        response = client.patch(
            f"/api/v1/applications/{application.id}/notes/{note.id}",
            {"content": "Updated", "isPinned": True},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["content"] == "Updated"
        assert response.data["isPinned"] is True

    def test_delete_note(self):
        user, application = self._setup()
        note = add_note(application, content="To delete")
        client = get_auth_client(user)
        response = client.delete(f"/api/v1/applications/{application.id}/notes/{note.id}")
        assert response.status_code == 204

    def test_note_not_found(self):
        user, application = self._setup()
        client = get_auth_client(user)
        response = client.patch(
            f"/api/v1/applications/{application.id}/notes/{uuid.uuid4()}",
            {"content": "nope"},
            format="json",
        )
        assert response.status_code == 404


@pytest.mark.django_db
class TestApplicationEventAPI:
    def test_list_events(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id)
        update_application(application, {"status": "applied"})
        client = get_auth_client(user)
        response = client.get(f"/api/v1/applications/{application.id}/events")
        assert response.status_code == 200
        # 1 from creation + 1 from status change
        assert len(response.data) >= 2


@pytest.mark.django_db
class TestApplicationHistoryAPI:
    def test_list_history(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        job_posting = _create_job_posting()
        application = create_application(user=user, job_posting_id=job_posting.id)
        update_application(application, {"status": "applied"})
        update_application(application, {"status": "interviewing"})
        client = get_auth_client(user)
        response = client.get(f"/api/v1/applications/{application.id}/history")
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_history_not_found(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.get(f"/api/v1/applications/{uuid.uuid4()}/history")
        assert response.status_code == 404
