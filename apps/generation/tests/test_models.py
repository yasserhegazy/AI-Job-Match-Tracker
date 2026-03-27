import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

from apps.common.enums import (
    ChangeType,
    CoverLetterTone,
    GenerationStatus,
    SectionType,
)
from apps.generation.models import (
    CoverLetter,
    GeneratedArtifactRun,
    ResumeVersion,
    ResumeVersionChange,
    ResumeVersionSection,
)
from apps.jobs.models import JobPosting
from apps.resumes.models import BaseResume

User = get_user_model()


@pytest.fixture
def user(db):
    return User.objects.create_user(email="gen@example.com", password="password123")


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
        title="Backend Engineer",
        company_name="Acme Corp",
    )


@pytest.fixture
def resume_version(user, base_resume, job_posting):
    return ResumeVersion.objects.create(
        base_resume=base_resume,
        job_posting=job_posting,
        user=user,
    )


@pytest.mark.django_db
class TestResumeVersion:
    def test_create_version(self, resume_version):
        assert resume_version.status == GenerationStatus.PENDING
        assert resume_version.content == {}
        assert resume_version.ats_score is None

    def test_unique_constraint(self, user, base_resume, job_posting, resume_version):
        with pytest.raises(IntegrityError):
            ResumeVersion.objects.create(
                base_resume=base_resume,
                job_posting=job_posting,
                user=user,
            )

    def test_cascade_on_user_delete(self, resume_version):
        user = resume_version.user
        user.delete()
        assert ResumeVersion.objects.count() == 0

    def test_str(self, resume_version):
        resume_version.version_label = "v1"
        assert "v1" in str(resume_version)


@pytest.mark.django_db
class TestResumeVersionSection:
    def test_create_section(self, resume_version):
        section = ResumeVersionSection.objects.create(
            resume_version=resume_version,
            section_type=SectionType.SUMMARY,
            original_content={"text": "Original"},
            tailored_content={"text": "Tailored"},
            sort_order=0,
        )
        assert section.is_modified is False
        assert section.user_edited is False

    def test_unique_constraint(self, resume_version):
        ResumeVersionSection.objects.create(
            resume_version=resume_version,
            section_type=SectionType.SKILLS,
            sort_order=0,
        )
        with pytest.raises(IntegrityError):
            ResumeVersionSection.objects.create(
                resume_version=resume_version,
                section_type=SectionType.SKILLS,
                sort_order=1,
            )

    def test_cascade_on_version_delete(self, resume_version):
        ResumeVersionSection.objects.create(
            resume_version=resume_version,
            section_type=SectionType.EXPERIENCE,
            sort_order=1,
        )
        resume_version.delete()
        assert ResumeVersionSection.objects.count() == 0


@pytest.mark.django_db
class TestResumeVersionChange:
    def test_create_change(self, resume_version):
        section = ResumeVersionSection.objects.create(
            resume_version=resume_version,
            section_type=SectionType.EXPERIENCE,
            sort_order=0,
        )
        change = ResumeVersionChange.objects.create(
            resume_version_section=section,
            change_type=ChangeType.MODIFIED,
            field_path="experiences.0.title",
            original_value="Engineer",
            new_value="Senior Engineer",
            reason="Better match for the job",
        )
        assert change.change_type == ChangeType.MODIFIED
        assert change.reason == "Better match for the job"


@pytest.mark.django_db
class TestCoverLetter:
    def test_create_cover_letter(self, user, job_posting):
        letter = CoverLetter.objects.create(
            job_posting=job_posting,
            user=user,
            tone=CoverLetterTone.ENTHUSIASTIC,
        )
        assert letter.status == GenerationStatus.PENDING
        assert letter.tone == CoverLetterTone.ENTHUSIASTIC
        assert letter.content is None

    def test_cascade_on_job_delete(self, user, job_posting):
        CoverLetter.objects.create(job_posting=job_posting, user=user)
        job_posting.delete()
        assert CoverLetter.objects.count() == 0


@pytest.mark.django_db
class TestGeneratedArtifactRun:
    def test_create_run(self, resume_version):
        run = GeneratedArtifactRun.objects.create(
            artifact_type="resume_version",
            artifact_id=resume_version.id,
            status=GenerationStatus.GENERATING,
        )
        assert run.prompt_tokens is None
        assert run.cost_estimate is None

    def test_str(self, resume_version):
        run = GeneratedArtifactRun.objects.create(
            artifact_type="resume_version",
            artifact_id=resume_version.id,
        )
        assert "resume_version" in str(run)
