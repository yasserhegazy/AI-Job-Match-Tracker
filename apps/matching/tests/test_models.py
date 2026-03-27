import pytest
from django.contrib.auth import get_user_model

from apps.common.enums import AnalysisStatus, GapSeverity
from apps.jobs.models import JobPosting, JobRequirement
from apps.matching.models import (
    JobAnalysis,
    JobAnalysisEvidence,
    JobAnalysisGap,
    JobAnalysisRun,
    JobAnalysisScoreComponent,
    JobAnalysisStrength,
)
from apps.resumes.models import BaseResume

User = get_user_model()


def _setup_user_and_job():
    user = User.objects.create_user(email="match@example.com", password="password123")
    job = JobPosting.objects.create(
        user=user, title="Backend Dev", company_name="Acme", source_type="text",
    )
    resume = BaseResume.objects.create(
        user=user,
        profile=user.profile,
        title="My Resume",
        file_name="r.pdf",
        file_path="/r.pdf",
        file_type="pdf",
        file_size_bytes=100,
    )
    return user, job, resume


@pytest.mark.django_db
class TestJobAnalysisModel:
    def test_create(self):
        user, job, resume = _setup_user_and_job()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        assert analysis.status == AnalysisStatus.PENDING
        assert analysis.overall_score is None
        assert str(analysis.job_posting_id) in str(analysis)

    def test_unique_together(self):
        user, job, resume = _setup_user_and_job()
        JobAnalysis.objects.create(job_posting=job, base_resume=resume, user=user)
        with pytest.raises(Exception):
            JobAnalysis.objects.create(job_posting=job, base_resume=resume, user=user)

    def test_cascade_on_job_delete(self):
        user, job, resume = _setup_user_and_job()
        JobAnalysis.objects.create(job_posting=job, base_resume=resume, user=user)
        job.delete()
        assert JobAnalysis.objects.count() == 0

    def test_cascade_on_resume_delete(self):
        user, job, resume = _setup_user_and_job()
        JobAnalysis.objects.create(job_posting=job, base_resume=resume, user=user)
        resume.delete()
        assert JobAnalysis.objects.count() == 0


@pytest.mark.django_db
class TestJobAnalysisRunModel:
    def test_create(self):
        user, job, resume = _setup_user_and_job()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        run = JobAnalysisRun.objects.create(
            job_analysis=analysis, run_type="rule_based",
        )
        assert run.status == AnalysisStatus.PENDING
        assert run.score is None
        assert "rule_based" in str(run)

    def test_cascade_on_analysis_delete(self):
        user, job, resume = _setup_user_and_job()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        JobAnalysisRun.objects.create(job_analysis=analysis, run_type="rule_based")
        analysis.delete()
        assert JobAnalysisRun.objects.count() == 0


@pytest.mark.django_db
class TestScoreComponentModel:
    def test_create(self):
        user, job, resume = _setup_user_and_job()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        comp = JobAnalysisScoreComponent.objects.create(
            job_analysis=analysis, component_name="skills_match", score=85.5, weight=0.5,
        )
        assert str(comp) == "skills_match: 85.50"

    def test_unique_together(self):
        user, job, resume = _setup_user_and_job()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        JobAnalysisScoreComponent.objects.create(
            job_analysis=analysis, component_name="skills_match", score=80,
        )
        with pytest.raises(Exception):
            JobAnalysisScoreComponent.objects.create(
                job_analysis=analysis, component_name="skills_match", score=90,
            )


@pytest.mark.django_db
class TestStrengthModel:
    def test_create(self):
        user, job, resume = _setup_user_and_job()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        s = JobAnalysisStrength.objects.create(
            job_analysis=analysis, title="Good skills", description="Details",
        )
        assert str(s) == "Good skills"


@pytest.mark.django_db
class TestGapModel:
    def test_create_with_severity(self):
        user, job, resume = _setup_user_and_job()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        gap = JobAnalysisGap.objects.create(
            job_analysis=analysis,
            title="Missing Python",
            description="Details",
            severity=GapSeverity.HIGH,
        )
        assert gap.severity == "high"
        assert "high" in str(gap)


@pytest.mark.django_db
class TestEvidenceModel:
    def test_create(self):
        import uuid
        user, job, resume = _setup_user_and_job()
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        ev = JobAnalysisEvidence.objects.create(
            job_analysis=analysis,
            evidence_type="skill",
            source_entity_type="profile_skill",
            source_entity_id=uuid.uuid4(),
        )
        assert ev.is_inferred is False
        assert ev.target_requirement is None

    def test_evidence_with_requirement(self):
        import uuid
        user, job, resume = _setup_user_and_job()
        req = JobRequirement.objects.create(
            job_posting=job, requirement_text="Python 3+", category="must_have",
        )
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        ev = JobAnalysisEvidence.objects.create(
            job_analysis=analysis,
            evidence_type="skill",
            source_entity_type="profile_skill",
            source_entity_id=uuid.uuid4(),
            target_requirement=req,
            relevance_score=0.95,
        )
        assert ev.target_requirement == req

    def test_requirement_set_null_on_delete(self):
        import uuid
        user, job, resume = _setup_user_and_job()
        req = JobRequirement.objects.create(
            job_posting=job, requirement_text="Test", category="must_have",
        )
        analysis = JobAnalysis.objects.create(
            job_posting=job, base_resume=resume, user=user,
        )
        ev = JobAnalysisEvidence.objects.create(
            job_analysis=analysis,
            evidence_type="skill",
            source_entity_type="profile_skill",
            source_entity_id=uuid.uuid4(),
            target_requirement=req,
        )
        req.delete()
        ev.refresh_from_db()
        assert ev.target_requirement is None
