"""Tests for analytics service layer and underlying selectors."""

from unittest.mock import MagicMock, patch

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.analytics.selectors.dashboard_queries import (
    _compute_average_severity,
    _compute_conversion_rates,
    get_application_counts,
    get_applications_by_status,
    get_generation_counts,
    get_match_score_stats,
    get_pipeline_stats,
    get_recent_activity,
    get_resume_insights,
    get_skill_gap_trends,
    get_total_jobs_tracked,
)
from apps.analytics.services.dashboard_service import get_dashboard_overview
from apps.analytics.services.pipeline_service import get_pipeline_stats as pipeline_service
from apps.analytics.services.resume_insights_service import get_resume_insights as insights_service
from apps.analytics.services.skill_gap_service import get_skill_gap_trends as skill_gap_service
from apps.resumes.services.upload_resume import upload_resume

User = get_user_model()


def make_pdf(name="test.pdf", size=1024):
    return SimpleUploadedFile(name, b"%PDF-" + b"x" * size, content_type="application/pdf")


@pytest.fixture(autouse=True)
def clear_cache():
    """Clear Django cache before each test."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def user(db):
    return User.objects.create_user(email="analytics@example.com", password="password123")


# ---------------------------------------------------------------------------
# Selector unit tests — models not installed yet, should return safe defaults
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestSelectorDefaults:
    """When dependent apps (applications, matching, etc.) are not installed,
    selectors should return safe empty/zero defaults."""

    def test_application_counts_default(self, user):
        result = get_application_counts(user)
        assert result == {"total": 0, "active": 0}

    def test_applications_by_status_default(self, user):
        assert get_applications_by_status(user) == {}

    def test_match_score_stats_default(self, user):
        result = get_match_score_stats(user)
        assert result == {"average": None, "top": None}

    def test_total_jobs_tracked_default(self, user):
        assert get_total_jobs_tracked(user) == 0

    def test_generation_counts_default(self, user):
        result = get_generation_counts(user)
        assert result == {"resumes": 0, "cover_letters": 0}

    def test_recent_activity_default(self, user):
        assert get_recent_activity(user) == []

    def test_skill_gap_trends_default(self, user):
        result = get_skill_gap_trends(user)
        assert result == {"trends": [], "total": 0, "most_common": []}

    def test_pipeline_stats_default(self, user):
        result = get_pipeline_stats(user)
        assert result["total_in_pipeline"] == 0
        assert result["conversion_rates"]["saved_to_applied"] == 0.0
        assert result["average_time_in_stage"] == {}
        assert isinstance(result["weekly_applications"], list)
        assert len(result["weekly_applications"]) == 12
        assert all(w["count"] == 0 for w in result["weekly_applications"])


# ---------------------------------------------------------------------------
# Resume insights (uses existing resumes app)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestResumeInsightsSelector:
    def test_counts_base_resumes(self, user):
        upload_resume(user, make_pdf("a.pdf"), "Resume A")
        upload_resume(user, make_pdf("b.pdf"), "Resume B")

        result = get_resume_insights(user)
        assert result["total_base_resumes"] == 2

    def test_excludes_archived_resumes(self, user):
        from django.utils import timezone

        r1 = upload_resume(user, make_pdf("a.pdf"), "Active")
        r2 = upload_resume(user, make_pdf("b.pdf"), "Archived")
        r2.archived_at = timezone.now()
        r2.save()

        result = get_resume_insights(user)
        assert result["total_base_resumes"] == 1

    def test_versions_default_zero_without_generation_app(self, user):
        result = get_resume_insights(user)
        assert result["total_versions"] == 0
        assert result["average_ats_score"] is None
        assert result["best_ats_score"] is None
        assert result["versions_per_job"] == 0.0
        assert result["most_tailored_sections"] == []


# ---------------------------------------------------------------------------
# Severity computation
# ---------------------------------------------------------------------------


class TestAverageSeverity:
    def test_high_average(self):
        assert _compute_average_severity(["high", "high", "critical"]) == "high"

    def test_low_average(self):
        assert _compute_average_severity(["low", "low", "medium"]) == "low"

    def test_empty_returns_medium(self):
        assert _compute_average_severity([]) == "medium"

    def test_mixed(self):
        result = _compute_average_severity(["low", "medium", "high", "critical"])
        assert result == "medium"


# ---------------------------------------------------------------------------
# Conversion rate computation
# ---------------------------------------------------------------------------


class TestConversionRates:
    def test_with_mock_queryset(self):
        mock_qs = MagicMock()
        mock_qs.values.return_value.annotate.return_value.values_list.return_value = [
            ("saved", 4),
            ("applied", 3),
            ("interviewing", 2),
            ("offer", 1),
        ]
        rates = _compute_conversion_rates(mock_qs)
        assert rates["saved_to_applied"] > 0
        assert rates["applied_to_interview"] > 0
        assert rates["interview_to_offer"] > 0

    def test_empty_queryset(self):
        mock_qs = MagicMock()
        mock_qs.values.return_value.annotate.return_value.values_list.return_value = []
        rates = _compute_conversion_rates(mock_qs)
        assert rates["saved_to_applied"] == 0.0
        assert rates["applied_to_interview"] == 0.0
        assert rates["interview_to_offer"] == 0.0


# ---------------------------------------------------------------------------
# Service layer tests (caching + composition)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestDashboardOverviewService:
    def test_returns_expected_keys(self, user):
        data = get_dashboard_overview(user)
        expected_keys = {
            "total_applications",
            "active_applications",
            "average_match_score",
            "total_jobs_tracked",
            "resume_versions_generated",
            "cover_letters_generated",
            "top_match_score",
            "applications_by_status",
            "recent_activity",
        }
        assert set(data.keys()) == expected_keys

    def test_caching_works(self, user):
        first = get_dashboard_overview(user)
        # Calling again should return cached result
        second = get_dashboard_overview(user)
        assert first == second

    def test_defaults_for_new_user(self, user):
        data = get_dashboard_overview(user)
        assert data["total_applications"] == 0
        assert data["active_applications"] == 0
        assert data["average_match_score"] is None
        assert data["total_jobs_tracked"] == 0
        assert data["resume_versions_generated"] == 0
        assert data["cover_letters_generated"] == 0
        assert data["top_match_score"] is None
        assert data["applications_by_status"] == {}
        assert data["recent_activity"] == []


@pytest.mark.django_db
class TestSkillGapService:
    def test_returns_expected_keys(self, user):
        data = skill_gap_service(user)
        assert "trends" in data
        assert "totalGapsIdentified" in data or "total_gaps_identified" in data
        assert "mostCommonGaps" in data or "most_common_gaps" in data

    def test_caching(self, user):
        first = skill_gap_service(user)
        second = skill_gap_service(user)
        assert first == second


@pytest.mark.django_db
class TestResumeInsightsService:
    def test_returns_expected_keys(self, user):
        data = insights_service(user)
        expected = {
            "total_base_resumes",
            "total_versions",
            "average_ats_score",
            "best_ats_score",
            "versions_per_job",
            "most_tailored_sections",
        }
        assert set(data.keys()) == expected

    def test_with_resumes(self, user):
        upload_resume(user, make_pdf("a.pdf"), "A")
        data = insights_service(user)
        assert data["total_base_resumes"] == 1


@pytest.mark.django_db
class TestPipelineService:
    def test_returns_expected_keys(self, user):
        data = pipeline_service(user)
        expected = {
            "total_in_pipeline",
            "conversion_rates",
            "average_time_in_stage",
            "weekly_applications",
        }
        assert set(data.keys()) == expected

    def test_defaults(self, user):
        data = pipeline_service(user)
        assert data["total_in_pipeline"] == 0
