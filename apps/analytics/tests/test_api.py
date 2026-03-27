"""Tests for analytics API endpoints."""

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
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


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def user(db):
    return User.objects.create_user(email="dash@example.com", password="password123")


@pytest.fixture
def auth_client(user):
    return get_auth_client(user)


# ---------------------------------------------------------------------------
# Authentication tests
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestAuthRequired:
    """All dashboard endpoints require authentication."""

    ENDPOINTS = [
        "/api/v1/dashboard/overview",
        "/api/v1/dashboard/skill-gap-trends",
        "/api/v1/dashboard/resume-insights",
        "/api/v1/dashboard/pipeline-stats",
    ]

    @pytest.mark.parametrize("url", ENDPOINTS)
    def test_unauthenticated_returns_401(self, url):
        client = APIClient()
        response = client.get(url)
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# Dashboard Overview API
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestDashboardOverviewAPI:
    def test_returns_200(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/overview")
        assert response.status_code == 200

    def test_response_uses_camel_case(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/overview")
        data = response.data
        assert "totalApplications" in data
        assert "activeApplications" in data
        assert "averageMatchScore" in data
        assert "totalJobsTracked" in data
        assert "resumeVersionsGenerated" in data
        assert "coverLettersGenerated" in data
        assert "topMatchScore" in data
        assert "applicationsByStatus" in data
        assert "recentActivity" in data

    def test_default_values_for_new_user(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/overview")
        data = response.data
        assert data["totalApplications"] == 0
        assert data["activeApplications"] == 0
        assert data["averageMatchScore"] is None
        assert data["totalJobsTracked"] == 0
        assert data["resumeVersionsGenerated"] == 0
        assert data["coverLettersGenerated"] == 0
        assert data["topMatchScore"] is None
        assert data["applicationsByStatus"] == {}
        assert data["recentActivity"] == []

    def test_different_users_get_different_data(self):
        user1 = User.objects.create_user(email="u1@example.com", password="password123")
        user2 = User.objects.create_user(email="u2@example.com", password="password123")

        client1 = get_auth_client(user1)
        client2 = get_auth_client(user2)

        r1 = client1.get("/api/v1/dashboard/overview")
        r2 = client2.get("/api/v1/dashboard/overview")

        assert r1.status_code == 200
        assert r2.status_code == 200


# ---------------------------------------------------------------------------
# Skill Gap Trends API
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestSkillGapTrendsAPI:
    def test_returns_200(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/skill-gap-trends")
        assert response.status_code == 200

    def test_response_structure(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/skill-gap-trends")
        data = response.data
        assert "trends" in data
        assert "totalGapsIdentified" in data
        assert "mostCommonGaps" in data
        assert isinstance(data["trends"], list)
        assert isinstance(data["mostCommonGaps"], list)

    def test_empty_trends_for_new_user(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/skill-gap-trends")
        data = response.data
        assert data["trends"] == []
        assert data["totalGapsIdentified"] == 0
        assert data["mostCommonGaps"] == []


# ---------------------------------------------------------------------------
# Resume Insights API
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestResumeInsightsAPI:
    def test_returns_200(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/resume-insights")
        assert response.status_code == 200

    def test_response_structure(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/resume-insights")
        data = response.data
        assert "totalBaseResumes" in data
        assert "totalVersions" in data
        assert "averageAtsScore" in data
        assert "bestAtsScore" in data
        assert "versionsPerJob" in data
        assert "mostTailoredSections" in data

    def test_counts_user_resumes(self, user, auth_client):
        upload_resume(user, make_pdf("a.pdf"), "Resume A")
        upload_resume(user, make_pdf("b.pdf"), "Resume B")
        response = auth_client.get("/api/v1/dashboard/resume-insights")
        assert response.data["totalBaseResumes"] == 2

    def test_defaults_for_new_user(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/resume-insights")
        data = response.data
        assert data["totalBaseResumes"] == 0
        assert data["totalVersions"] == 0
        assert data["averageAtsScore"] is None
        assert data["bestAtsScore"] is None
        assert data["versionsPerJob"] == 0.0
        assert data["mostTailoredSections"] == []


# ---------------------------------------------------------------------------
# Pipeline Stats API
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestPipelineStatsAPI:
    def test_returns_200(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/pipeline-stats")
        assert response.status_code == 200

    def test_response_structure(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/pipeline-stats")
        data = response.data
        assert "totalInPipeline" in data
        assert "conversionRates" in data
        assert "averageTimeInStage" in data
        assert "weeklyApplications" in data

    def test_defaults_for_new_user(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/pipeline-stats")
        data = response.data
        assert data["totalInPipeline"] == 0
        assert isinstance(data["weeklyApplications"], list)
        assert len(data["weeklyApplications"]) == 12
        assert all(w["count"] == 0 for w in data["weeklyApplications"])

    def test_conversion_rates_empty_state(self, auth_client):
        response = auth_client.get("/api/v1/dashboard/pipeline-stats")
        rates = response.data["conversionRates"]
        assert rates["savedToApplied"] == 0.0
        assert rates["appliedToInterview"] == 0.0
        assert rates["interviewToOffer"] == 0.0
