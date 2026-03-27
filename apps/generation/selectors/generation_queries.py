from django.db.models import QuerySet

from apps.generation.models import (
    CoverLetter,
    ResumeVersion,
    ResumeVersionSection,
)


def get_resume_versions(user) -> QuerySet[ResumeVersion]:
    """Return all resume versions for the authenticated user."""
    return ResumeVersion.objects.filter(user=user)


def get_version_detail(user, version_id) -> ResumeVersion | None:
    """Return a single resume version with prefetched sections, or None."""
    try:
        return (
            ResumeVersion.objects.prefetch_related("sections__changes")
            .get(pk=version_id, user=user)
        )
    except ResumeVersion.DoesNotExist:
        return None


def get_sections(version: ResumeVersion) -> QuerySet[ResumeVersionSection]:
    """Return all sections for a resume version with their changes."""
    return version.sections.prefetch_related("changes").all()


def get_section_by_id(
    version: ResumeVersion, section_id
) -> ResumeVersionSection | None:
    """Return a specific section within a resume version, or None."""
    try:
        return version.sections.get(pk=section_id)
    except ResumeVersionSection.DoesNotExist:
        return None


def get_cover_letters(user) -> QuerySet[CoverLetter]:
    """Return all cover letters for the authenticated user."""
    return CoverLetter.objects.filter(user=user)


def get_cover_letter_detail(user, letter_id) -> CoverLetter | None:
    """Return a single cover letter or None."""
    try:
        return CoverLetter.objects.get(pk=letter_id, user=user)
    except CoverLetter.DoesNotExist:
        return None
