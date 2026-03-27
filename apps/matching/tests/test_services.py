from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model

from apps.common.enums import AnalysisStatus
from apps.jobs.models import JobPosting, JobRequirement, JobSkill
from apps.matching.models import (
    JobAnalysis,
    JobAnalysisEvidence,
    JobAnalysisGap,
    JobAnalysisRun,
    JobAnalysisScoreComponent,
    JobAnalysisStrength,
)
from apps.matching.services.evidence_mapper import (
    generate_gaps,
    generate_strengths,
    map_evidence,
)
from apps.matching.services.rule_based_scorer import RuleBasedScorer
from apps.matching.services.run_analysis import execute_analysis, initiate_analysis
from apps.profiles.models import (
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    Skill,
)
from apps.resumes.models import BaseResume

User = get_user_model()


# ---- Helpers ----


def _create_user(email="scorer@example.com"):
    return User.objects.create_user(email=email, password="password123")


def _create_job(user, **kwargs):
    defaults = {"title": "Backend Engineer", "company_name": "Acme", "source_type": "text"}
    defaults.update(kwargs)
    return JobPosting.objects.create(user=user, **defaults)


def _create_resume(user):
    return BaseResume.objects.create(
        user=user,
        profile=user.profile,
        title="Resume",
        file_name="r.pdf",
        file_path="/r.pdf",
        file_type="pdf",
        file_size_bytes=100,
    )


def _create_skill(slug, display_name=None):
    return Skill.objects.create(slug=slug, display_name=display_name or slug.title())


def _add_job_skill(job, skill, is_required=True):
    return JobSkill.objects.create(
        job_posting=job, skill=skill, is_required=is_required,
    )


def _add_profile_skill(profile, skill):
    return ProfileSkill.objects.create(profile=profile, skill=skill, source="manual")


# ===========================================================================
# RuleBasedScorer Tests
# ===========================================================================


@pytest.mark.django_db
class TestSkillsMatchScore:
    def test_full_match(self):
        user = _create_user()
        job = _create_job(user)
        py = _create_skill("python")
        dj = _create_skill("django")
        _add_job_skill(job, py)
        _add_job_skill(job, dj)
        _add_profile_skill(user.profile, py)
        _add_profile_skill(user.profile, dj)

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._skills_match_score() == 100.0

    def test_partial_match(self):
        user = _create_user()
        job = _create_job(user)
        py = _create_skill("python")
        dj = _create_skill("django")
        go = _create_skill("go")
        _add_job_skill(job, py)
        _add_job_skill(job, dj)
        _add_job_skill(job, go)
        _add_profile_skill(user.profile, py)

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._skills_match_score() == pytest.approx(33.33, abs=0.01)

    def test_no_match(self):
        user = _create_user()
        job = _create_job(user)
        py = _create_skill("python")
        _add_job_skill(job, py)

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._skills_match_score() == 0.0

    def test_no_required_skills(self):
        user = _create_user()
        job = _create_job(user)

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._skills_match_score() == 100.0

    def test_nice_to_have_skills_excluded(self):
        user = _create_user()
        job = _create_job(user)
        py = _create_skill("python")
        dj = _create_skill("django")
        _add_job_skill(job, py, is_required=True)
        _add_job_skill(job, dj, is_required=False)
        _add_profile_skill(user.profile, py)

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._skills_match_score() == 100.0

    def test_half_match(self):
        user = _create_user()
        job = _create_job(user)
        py = _create_skill("python")
        dj = _create_skill("django")
        _add_job_skill(job, py)
        _add_job_skill(job, dj)
        _add_profile_skill(user.profile, py)

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._skills_match_score() == 50.0


@pytest.mark.django_db
class TestExperienceMatchScore:
    def test_meets_requirement(self):
        user = _create_user()
        user.profile.years_of_experience = 6
        user.profile.save()
        job = _create_job(user, experience_level="senior")

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._experience_match_score() == 100.0

    def test_exceeds_requirement(self):
        user = _create_user()
        user.profile.years_of_experience = 15
        user.profile.save()
        job = _create_job(user, experience_level="senior")

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._experience_match_score() == 100.0

    def test_below_requirement(self):
        user = _create_user()
        user.profile.years_of_experience = 2
        user.profile.save()
        job = _create_job(user, experience_level="senior")  # 5 yrs

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._experience_match_score() == 40.0

    def test_no_experience_level(self):
        user = _create_user()
        job = _create_job(user, experience_level="")

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._experience_match_score() == 100.0

    def test_junior_always_100(self):
        user = _create_user()
        user.profile.years_of_experience = 0
        user.profile.save()
        job = _create_job(user, experience_level="junior")

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._experience_match_score() == 100.0

    def test_no_profile_experience(self):
        user = _create_user()
        job = _create_job(user, experience_level="mid")  # 3 yrs

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._experience_match_score() == 0.0


@pytest.mark.django_db
class TestEducationMatchScore:
    def test_meets_requirement(self):
        user = _create_user()
        job = _create_job(user)
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Bachelor degree in CS required",
            category="must_have",
        )
        ProfileEducation.objects.create(
            profile=user.profile, institution_name="MIT",
            degree_name="Bachelor of Science", source="manual",
        )

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._education_match_score() == 100.0

    def test_exceeds_requirement(self):
        user = _create_user()
        job = _create_job(user)
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Bachelor degree required",
            category="must_have",
        )
        ProfileEducation.objects.create(
            profile=user.profile, institution_name="MIT",
            degree_name="Master of Science", source="manual",
        )

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._education_match_score() == 100.0

    def test_below_requirement(self):
        user = _create_user()
        job = _create_job(user)
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Master degree required",
            category="must_have",
        )
        ProfileEducation.objects.create(
            profile=user.profile, institution_name="College",
            degree_name="Bachelor of Arts", source="manual",
        )

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._education_match_score() == 75.0  # 3/4 * 100

    def test_no_education_requirement(self):
        user = _create_user()
        job = _create_job(user)

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._education_match_score() == 100.0

    def test_no_education_on_profile(self):
        user = _create_user()
        job = _create_job(user)
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Bachelor degree required",
            category="must_have",
        )

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._education_match_score() == 0.0

    def test_phd_requirement(self):
        user = _create_user()
        job = _create_job(user)
        JobRequirement.objects.create(
            job_posting=job, requirement_text="PhD preferred",
            category="must_have",
        )
        ProfileEducation.objects.create(
            profile=user.profile, institution_name="MIT",
            degree_name="Master of Science", source="manual",
        )

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._education_match_score() == 80.0  # 4/5 * 100

    def test_nice_to_have_ignored(self):
        user = _create_user()
        job = _create_job(user)
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Master degree preferred",
            category="nice_to_have",
        )

        scorer = RuleBasedScorer(job, user.profile)
        assert scorer._education_match_score() == 100.0


@pytest.mark.django_db
class TestOverallScore:
    def test_perfect_score(self):
        user = _create_user()
        job = _create_job(user)
        py = _create_skill("python")
        _add_job_skill(job, py)
        _add_profile_skill(user.profile, py)

        scorer = RuleBasedScorer(job, user.profile)
        result = scorer.calculate_score()
        assert result["overall_score"] == 100.0
        assert result["components"]["skills_match"] == 100.0
        assert result["components"]["experience_match"] == 100.0
        assert result["components"]["education_match"] == 100.0

    def test_weighted_average(self):
        user = _create_user()
        user.profile.years_of_experience = 2
        user.profile.save()
        job = _create_job(user, experience_level="senior")  # needs 5
        py = _create_skill("python")
        dj = _create_skill("django")
        _add_job_skill(job, py)
        _add_job_skill(job, dj)
        _add_profile_skill(user.profile, py)
        _add_profile_skill(user.profile, dj)

        scorer = RuleBasedScorer(job, user.profile)
        result = scorer.calculate_score()
        # skills: 100, exp: 40, edu: 100
        expected = 100 * 0.5 + 40 * 0.3 + 100 * 0.2
        assert result["overall_score"] == pytest.approx(expected, abs=0.01)

    def test_all_zero(self):
        user = _create_user()
        job = _create_job(user, experience_level="senior")
        py = _create_skill("python")
        _add_job_skill(job, py)
        JobRequirement.objects.create(
            job_posting=job, requirement_text="Master degree required",
            category="must_have",
        )

        scorer = RuleBasedScorer(job, user.profile)
        result = scorer.calculate_score()
        assert result["components"]["skills_match"] == 0.0
        assert result["components"]["experience_match"] == 0.0
        assert result["components"]["education_match"] == 0.0
        assert result["overall_score"] == 0.0


# ===========================================================================
# Evidence Mapper Tests
# ===========================================================================


@pytest.mark.django_db
class TestMapEvidence:
    def test_maps_matching_skills(self):
        user = _create_user("ev@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        py = _create_skill("python")
        _add_job_skill(job, py)
        _add_profile_skill(user.profile, py)
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )

        records = map_evidence(analysis, job, user.profile)

        assert len([r for r in records if r.evidence_type == "skill"]) == 1

    def test_maps_experiences(self):
        user = _create_user("ev2@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        ProfileExperience.objects.create(
            profile=user.profile, company_name="Corp", title="Dev", source="manual",
        )
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )

        records = map_evidence(analysis, job, user.profile)

        exp_records = [r for r in records if r.evidence_type == "experience"]
        assert len(exp_records) == 1

    def test_maps_education_and_projects(self):
        user = _create_user("ev3@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        ProfileEducation.objects.create(
            profile=user.profile, institution_name="MIT",
            degree_name="BS CS", source="manual",
        )
        ProfileProject.objects.create(
            profile=user.profile, name="OSS Project", source="manual",
        )
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )

        records = map_evidence(analysis, job, user.profile)

        types = {r.evidence_type for r in records}
        assert "education" in types
        assert "project" in types


@pytest.mark.django_db
class TestGenerateStrengths:
    def test_generates_for_high_scores(self):
        user = _create_user("str@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        result = {
            "overall_score": 90,
            "components": {"skills_match": 80, "experience_match": 90, "education_match": 100},
        }

        strengths = generate_strengths(analysis, result, job, user.profile)

        titles = {s.title for s in strengths}
        assert "Strong Skills Match" in titles
        assert "Sufficient Experience" in titles
        assert "Education Requirements Met" in titles

    def test_no_strengths_for_low_scores(self):
        user = _create_user("str2@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        result = {
            "overall_score": 20,
            "components": {"skills_match": 20, "experience_match": 30, "education_match": 10},
        }

        strengths = generate_strengths(analysis, result, job, user.profile)

        category_titles = {s.title for s in strengths}
        assert "Strong Skills Match" not in category_titles
        assert "Sufficient Experience" not in category_titles


@pytest.mark.django_db
class TestGenerateGaps:
    def test_generates_skill_gaps(self):
        user = _create_user("gap@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        py = _create_skill("python")
        _add_job_skill(job, py)
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        result = {
            "overall_score": 50,
            "components": {"skills_match": 0, "experience_match": 100, "education_match": 100},
        }

        gaps = generate_gaps(analysis, result, job, user.profile)

        skill_gaps = [g for g in gaps if g.category == "skills"]
        assert len(skill_gaps) == 1
        assert "Python" in skill_gaps[0].title

    def test_experience_gap_severity(self):
        user = _create_user("gap2@example.com")
        job = _create_job(user, experience_level="senior")
        resume = _create_resume(user)
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        result = {
            "overall_score": 30,
            "components": {"skills_match": 100, "experience_match": 20, "education_match": 100},
        }

        gaps = generate_gaps(analysis, result, job, user.profile)

        exp_gaps = [g for g in gaps if g.category == "experience"]
        assert len(exp_gaps) == 1
        assert exp_gaps[0].severity == "critical"


# ===========================================================================
# Analysis Service Tests
# ===========================================================================


@pytest.mark.django_db
class TestInitiateAnalysis:
    @patch("apps.matching.tasks.run_analysis_task.run_analysis_task")
    def test_creates_analysis_and_dispatches_task(self, mock_task):
        user = _create_user("init@example.com")
        job = _create_job(user)
        resume = _create_resume(user)

        analysis = initiate_analysis(
            job_posting=job, base_resume_id=resume.id, user=user,
        )

        assert analysis.status == AnalysisStatus.PENDING
        assert analysis.base_resume == resume
        mock_task.delay.assert_called_once_with(str(analysis.id))

    @patch("apps.matching.tasks.run_analysis_task.run_analysis_task")
    def test_returns_existing_completed(self, mock_task):
        user = _create_user("init2@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        existing = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
            status=AnalysisStatus.COMPLETED, overall_score=85,
        )

        result = initiate_analysis(
            job_posting=job, base_resume_id=resume.id, user=user,
        )

        assert result.id == existing.id
        mock_task.delay.assert_not_called()

    @patch("apps.matching.tasks.run_analysis_task.run_analysis_task")
    def test_rejects_in_progress(self, mock_task):
        from rest_framework.exceptions import ValidationError

        user = _create_user("init3@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
            status=AnalysisStatus.PROCESSING,
        )

        with pytest.raises(ValidationError, match="already in progress"):
            initiate_analysis(
                job_posting=job, base_resume_id=resume.id, user=user,
            )

    @patch("apps.matching.tasks.run_analysis_task.run_analysis_task")
    def test_force_regenerate_resets(self, mock_task):
        user = _create_user("init4@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        existing = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
            status=AnalysisStatus.COMPLETED, overall_score=85,
        )

        result = initiate_analysis(
            job_posting=job, base_resume_id=resume.id, user=user,
            force_regenerate=True,
        )

        assert result.id == existing.id
        result.refresh_from_db()
        assert result.status == AnalysisStatus.PENDING
        assert result.overall_score is None
        mock_task.delay.assert_called_once()

    @patch("apps.matching.tasks.run_analysis_task.run_analysis_task")
    def test_invalid_resume_id(self, mock_task):
        import uuid
        from rest_framework.exceptions import ValidationError

        user = _create_user("init5@example.com")
        job = _create_job(user)

        with pytest.raises(ValidationError, match="Resume not found"):
            initiate_analysis(
                job_posting=job, base_resume_id=uuid.uuid4(), user=user,
            )


@pytest.mark.django_db
class TestExecuteAnalysis:
    def test_full_pipeline(self):
        user = _create_user("exec@example.com")
        job = _create_job(user)
        resume = _create_resume(user)
        py = _create_skill("python")
        _add_job_skill(job, py)
        _add_profile_skill(user.profile, py)
        user.profile.years_of_experience = 5
        user.profile.save()

        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )

        result = execute_analysis(str(analysis.id))

        assert result.status == AnalysisStatus.COMPLETED
        assert result.overall_score is not None
        assert float(result.overall_score) > 0
        assert result.summary.startswith("Match score:")
        assert JobAnalysisRun.objects.filter(job_analysis=analysis).count() == 1
        assert JobAnalysisScoreComponent.objects.filter(job_analysis=analysis).count() == 3

    def test_creates_strengths_and_gaps(self):
        user = _create_user("exec2@example.com")
        job = _create_job(user, experience_level="senior")
        resume = _create_resume(user)
        py = _create_skill("python")
        dj = _create_skill("django")
        _add_job_skill(job, py)
        _add_job_skill(job, dj)
        _add_profile_skill(user.profile, py)

        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )

        execute_analysis(str(analysis.id))

        # Should have a gap for missing django skill and experience
        assert JobAnalysisGap.objects.filter(job_analysis=analysis).count() > 0
