import logging

from apps.generation.models import CoverLetter, ResumeVersion, ResumeVersionSection

logger = logging.getLogger(__name__)


def update_version_label(version: ResumeVersion, label: str) -> ResumeVersion:
    """Update the human-readable label on a resume version."""
    version.version_label = label
    version.save(update_fields=["version_label", "updated_at"])
    logger.info("Version label updated: version=%s label=%s", version.id, label)
    return version


def update_section_content(
    section: ResumeVersionSection, tailored_content: dict
) -> ResumeVersionSection:
    """Apply a user edit to a resume version section."""
    section.tailored_content = tailored_content
    section.user_edited = True
    section.is_modified = True
    section.save(update_fields=["tailored_content", "user_edited", "is_modified", "updated_at"])
    logger.info("Section edited by user: section=%s type=%s", section.id, section.section_type)
    return section


def update_cover_letter_content(
    letter: CoverLetter, validated_data: dict
) -> CoverLetter:
    """Update cover letter content (user edit)."""
    update_fields = ["updated_at"]

    if "content" in validated_data:
        letter.content = validated_data["content"]
        update_fields.append("content")

    if "contentHtml" in validated_data:
        letter.content_html = validated_data["contentHtml"]
        update_fields.append("content_html")

    letter.save(update_fields=update_fields)
    logger.info("Cover letter updated: letter=%s", letter.id)
    return letter


def delete_cover_letter(letter: CoverLetter) -> None:
    """Hard-delete a cover letter."""
    letter_id = letter.id
    letter.delete()
    logger.info("Cover letter deleted: letter=%s", letter_id)
