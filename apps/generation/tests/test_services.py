import uuid
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError

from apps.common.enums import GenerationStatus, SectionType
from apps.generation.models import (
    CoverLetter,
    GeneratedArtifactRun,
    ResumeVersion,
    ResumeVersionSection,
)
from apps.generation.services.generate_cover_letter import (
    execute_cover_letter_generation,
    initiate_cover_letter_generation,
)
from apps.generation.services.generate_resume import (
    execute_resume_generation,
    initiate_resume_generation,
)
from apps.generation.services.manage_versions import (
    delete_cover_letter,
    update_cover_letter_content,
    update_section_content,
    update_version_label,
)
from apps.jobs.models import JobPosting
from apps.resumes.models import BaseResume

User = get_user_model()


@pytest.fixture
def user(db):
    return User.objects.create_user(email="svc@example.com", password="password123")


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


# ---------------------------------------------------------------------------
# Resume generation services
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestInitiateResumeGeneration:
    @patch("apps.generation.tasks.generate_resume_task.generate_resume_task")
    def test_creates_pending_version(self, mock_task, user, base_resume, job_posting):
        version = initiate_resume_generation(
            user=user,
            job_posting_id=job_posting.id,
            base_resume_id=base_resume.id,
        )
        assert version.status == GenerationStatus.PENDING
        assert version.user == user
        mock_task.delay.assert_called_once_with(str(version.id))

    def test_invalid_resume(self, user, job_posting):
        with pytest.raises(ValidationError):
            initiate_resume_generation(
                user=user,
                job_posting_id=job_posting.id,
                base_resume_id=uuid.uuid4(),
            )

    def test_invalid_job_posting(self, user, base_resume):
        with pytest.raises(ValidationError):
            initiate_resume_generation(
                user=user,
                job_posting_id=uuid.uuid4(),
                base_resume_id=base_resume.id,
            )

    @patch("apps.generation.tasks.generate_resume_task.generate_resume_task")
    def test_duplicate_pair_rejected(self, mock_task, user, base_resume, job_posting):
        initiate_resume_generation(
            user=user,
            job_posting_id=job_posting.id,
            base_resume_id=base_resume.id,
        )
        with pytest.raises(ValidationError):
            initiate_resume_generation(
                user=user,
                job_posting_id=job_posting.id,
                base_resume_id=base_resume.id,
            )


@pytest.mark.django_db
class TestExecuteResumeGeneration:
    def test_creates_sections(self, user, base_resume, job_posting):
        version = ResumeVersion.objects.create(
            base_resume=base_resume,
            job_posting=job_posting,
            user=user,
        )
        result = execute_resume_generation(str(version.id))
        assert result.status == GenerationStatus.COMPLETED
        assert result.sections.count() == 5

        section_types = set(result.sections.values_list("section_type", flat=True))
        assert section_types == {s.value for s in SectionType}

    def test_creates_artifact_run(self, user, base_resume, job_posting):
        version = ResumeVersion.objects.create(
            base_resume=base_resume,
            job_posting=job_posting,
            user=user,
        )
        execute_resume_generation(str(version.id))
        run = GeneratedArtifactRun.objects.get(
            artifact_type="resume_version", artifact_id=version.id
        )
        assert run.status == GenerationStatus.COMPLETED
        assert run.completed_at is not None


# ---------------------------------------------------------------------------
# Cover letter generation services
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestInitiateCoverLetterGeneration:
    @patch(
        "apps.generation.tasks.generate_cover_letter_task.generate_cover_letter_task"
    )
    def test_creates_pending_letter(self, mock_task, user, job_posting):
        letter = initiate_cover_letter_generation(
            user=user,
            job_posting_id=job_posting.id,
            tone="enthusiastic",
        )
        assert letter.status == GenerationStatus.PENDING
        assert letter.tone == "enthusiastic"
        mock_task.delay.assert_called_once_with(str(letter.id))

    def test_invalid_job_posting(self, user):
        with pytest.raises(ValidationError):
            initiate_cover_letter_generation(
                user=user,
                job_posting_id=uuid.uuid4(),
            )

    def test_invalid_analysis_id(self, user, job_posting):
        with pytest.raises(ValidationError):
            initiate_cover_letter_generation(
                user=user,
                job_posting_id=job_posting.id,
                job_analysis_id=uuid.uuid4(),
            )


@pytest.mark.django_db
class TestExecuteCoverLetterGeneration:
    def test_generates_content(self, user, job_posting):
        letter = CoverLetter.objects.create(
            job_posting=job_posting,
            user=user,
            tone="professional",
        )
        result = execute_cover_letter_generation(str(letter.id))
        assert result.status == GenerationStatus.COMPLETED
        assert result.content is not None
        assert "Acme Corp" in result.content
        assert result.content_html is not None

    def test_creates_artifact_run(self, user, job_posting):
        letter = CoverLetter.objects.create(
            job_posting=job_posting,
            user=user,
        )
        execute_cover_letter_generation(str(letter.id))
        run = GeneratedArtifactRun.objects.get(
            artifact_type="cover_letter", artifact_id=letter.id
        )
        assert run.status == GenerationStatus.COMPLETED


# ---------------------------------------------------------------------------
# Manage versions services
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestManageVersions:
    def test_update_version_label(self, user, base_resume, job_posting):
        version = ResumeVersion.objects.create(
            base_resume=base_resume,
            job_posting=job_posting,
            user=user,
        )
        updated = update_version_label(version, "My Custom Label")
        assert updated.version_label == "My Custom Label"

    def test_update_section_content(self, user, base_resume, job_posting):
        version = ResumeVersion.objects.create(
            base_resume=base_resume,
            job_posting=job_posting,
            user=user,
        )
        section = ResumeVersionSection.objects.create(
            resume_version=version,
            section_type=SectionType.SUMMARY,
            original_content={"text": "Original"},
            tailored_content={"text": "AI Tailored"},
            sort_order=0,
        )
        new_content = {"text": "User Edited"}
        updated = update_section_content(section, new_content)
        assert updated.tailored_content == new_content
        assert updated.user_edited is True
        assert updated.is_modified is True

    def test_update_cover_letter_content(self, user, job_posting):
        letter = CoverLetter.objects.create(
            job_posting=job_posting,
            user=user,
            content="Old content",
        )
        updated = update_cover_letter_content(letter, {"content": "New content"})
        assert updated.content == "New content"

    def test_delete_cover_letter(self, user, job_posting):
        letter = CoverLetter.objects.create(
            job_posting=job_posting,
            user=user,
        )
        delete_cover_letter(letter)
        assert CoverLetter.objects.count() == 0
