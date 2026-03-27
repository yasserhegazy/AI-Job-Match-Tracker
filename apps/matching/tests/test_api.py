import uuid
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.enums import AnalysisStatus, GapSeverity
from apps.jobs.models import JobPosting, JobSkill
from apps.matching.models import (
    JobAnalysis,
    JobAnalysisEvidence,
    JobAnalysisGap,
    JobAnalysisScoreComponent,
    JobAnalysisStrength,
)
from apps.profiles.models import Skill
from apps.resumes.models import BaseResume

User = get_user_model()


def _auth_client(user):
    client = APIClient()
    token = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client


def _setup():
    user = User.objects.create_user(email="api@example.com", password="password123")
    job = JobPosting.objects.create(
        user=user, title="Dev", company_name="Acme", source_type="text",
    )
    resume = BaseResume.objects.create(
        user=user, profile=user.profile, title="My CV",
        file_name="r.pdf", file_path="/r.pdf", file_type="pdf", file_size_bytes=100,
    )
    return user, job, resume


# ---- POST /api/v1/jobs/{jobId}/analysis ----


@pytest.mark.django_db
class TestJobAnalysisCreateAPI:
    @patch("apps.matching.tasks.run_analysis_task.run_analysis_task")
    def test_trigger_analysis_returns_202(self, mock_task):
        user, job, resume = _setup()
        client = _auth_client(user)

        response = client.post(
            f"/api/v1/jobs/{job.id}/analysis",
            {"baseResumeId": str(resume.id), "forceRegenerate": False},
            format="json",
        )

        assert response.status_code == 202
        assert response.data["status"] == "pending"
        assert response.data["jobPostingId"] == str(job.id)
        mock_task.delay.assert_called_once()

    @patch("apps.matching.tasks.run_analysis_task.run_analysis_task")
    def test_returns_existing_completed_analysis(self, mock_task):
        user, job, resume = _setup()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
            status=AnalysisStatus.COMPLETED, overall_score=85,
        )
        client = _auth_client(user)

        response = client.post(
            f"/api/v1/jobs/{job.id}/analysis",
            {"baseResumeId": str(resume.id)},
            format="json",
        )

        assert response.status_code == 202
        assert response.data["id"] == str(analysis.id)
        mock_task.delay.assert_not_called()

    def test_job_not_found(self):
        user, _, resume = _setup()
        client = _auth_client(user)

        response = client.post(
            f"/api/v1/jobs/{uuid.uuid4()}/analysis",
            {"baseResumeId": str(resume.id)},
            format="json",
        )

        assert response.status_code == 404

    def test_unauthenticated(self):
        client = APIClient()
        response = client.post(
            f"/api/v1/jobs/{uuid.uuid4()}/analysis",
            {"baseResumeId": str(uuid.uuid4())},
            format="json",
        )
        assert response.status_code == 401

    @patch("apps.matching.tasks.run_analysis_task.run_analysis_task")
    def test_missing_base_resume_id(self, mock_task):
        user, job, _ = _setup()
        client = _auth_client(user)

        response = client.post(
            f"/api/v1/jobs/{job.id}/analysis",
            {},
            format="json",
        )

        assert response.status_code == 400


# ---- GET /api/v1/analyses/{analysisId} ----


@pytest.mark.django_db
class TestAnalysisDetailAPI:
    def test_get_detail(self):
        user, job, resume = _setup()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
            status=AnalysisStatus.COMPLETED, overall_score=88.5,
            summary="Match score: 88.5%",
        )
        JobAnalysisScoreComponent.objects.create(
            job_analysis=analysis, component_name="skills_match",
            score=90, weight=0.5,
        )
        client = _auth_client(user)

        response = client.get(f"/api/v1/analyses/{analysis.id}")

        assert response.status_code == 200
        assert response.data["overallScore"] == "88.50"
        assert len(response.data["scoreComponents"]) == 1
        assert response.data["scoreComponents"][0]["componentName"] == "skills_match"

    def test_not_found(self):
        user, _, _ = _setup()
        client = _auth_client(user)

        response = client.get(f"/api/v1/analyses/{uuid.uuid4()}")
        assert response.status_code == 404

    def test_cannot_access_other_user(self):
        user, job, resume = _setup()
        other = User.objects.create_user(email="other@example.com", password="password123")
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
            status=AnalysisStatus.COMPLETED,
        )
        client = _auth_client(other)

        response = client.get(f"/api/v1/analyses/{analysis.id}")
        assert response.status_code == 404


# ---- GET /api/v1/analyses/ ----


@pytest.mark.django_db
class TestAnalysisListAPI:
    def test_list_analyses(self):
        user, job, resume = _setup()
        JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
            status=AnalysisStatus.COMPLETED,
        )
        client = _auth_client(user)

        response = client.get("/api/v1/analyses")

        assert response.status_code == 200
        assert len(response.data) == 1

    def test_empty_list(self):
        user, _, _ = _setup()
        client = _auth_client(user)

        response = client.get("/api/v1/analyses")

        assert response.status_code == 200
        assert len(response.data) == 0

    def test_unauthenticated(self):
        client = APIClient()
        response = client.get("/api/v1/analyses")
        assert response.status_code == 401


# ---- GET /api/v1/analyses/{id}/evidence ----


@pytest.mark.django_db
class TestAnalysisEvidenceAPI:
    def test_list_evidence(self):
        user, job, resume = _setup()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        JobAnalysisEvidence.objects.create(
            job_analysis=analysis, evidence_type="skill",
            source_entity_type="profile_skill", source_entity_id=uuid.uuid4(),
        )
        client = _auth_client(user)

        response = client.get(f"/api/v1/analyses/{analysis.id}/evidence")

        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["evidenceType"] == "skill"

    def test_not_found(self):
        user, _, _ = _setup()
        client = _auth_client(user)

        response = client.get(f"/api/v1/analyses/{uuid.uuid4()}/evidence")
        assert response.status_code == 404


# ---- GET /api/v1/analyses/{id}/gaps ----


@pytest.mark.django_db
class TestAnalysisGapsAPI:
    def test_list_gaps(self):
        user, job, resume = _setup()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        JobAnalysisGap.objects.create(
            job_analysis=analysis, title="Missing Python",
            description="Need Python", severity=GapSeverity.HIGH,
        )
        client = _auth_client(user)

        response = client.get(f"/api/v1/analyses/{analysis.id}/gaps")

        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["severity"] == "high"


# ---- GET /api/v1/analyses/{id}/strengths ----


@pytest.mark.django_db
class TestAnalysisStrengthsAPI:
    def test_list_strengths(self):
        user, job, resume = _setup()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        JobAnalysisStrength.objects.create(
            job_analysis=analysis, title="Strong Skills",
            description="Great match", category="skills",
        )
        client = _auth_client(user)

        response = client.get(f"/api/v1/analyses/{analysis.id}/strengths")

        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["title"] == "Strong Skills"
