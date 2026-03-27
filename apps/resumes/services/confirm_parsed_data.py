import logging
from datetime import date

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.common.enums import ParseStatus
from apps.profiles.models import (
    CandidateProfile,
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    Skill,
)
from apps.resumes.models import ResumeParseRun

logger = logging.getLogger(__name__)


@transaction.atomic
def confirm_parsed_data(
    user,
    parse_run: ResumeParseRun,
    edited_data: dict,
    update_summary: bool = False,
) -> dict:
    """Apply reviewed/edited parsed data to profile sections.

    Source-scoped replace strategy:
    - Deletes all profile records with source="resume" for this user
    - Creates new records from confirmed data with source="resume"
    - Never touches source="manual" records

    Returns a summary of what was applied.
    """
    if parse_run.status != ParseStatus.COMPLETED:
        raise ValidationError(
            {"detail": "Only completed parse runs can be confirmed."}
        )

    profile = user.profile
    applied = {
        "summary": False,
        "skills": 0,
        "experiences": 0,
        "education": 0,
        "projects": 0,
    }

    # Summary (opt-in)
    if update_summary and edited_data.get("summary"):
        profile.summary = edited_data["summary"]
        profile.save(update_fields=["summary", "updated_at"])
        applied["summary"] = True

    # Skills — replace all source="resume"
    skills_data = edited_data.get("skills", [])
    if skills_data:
        profile.skills.filter(source="resume").delete()
        created_skills = _create_profile_skills(profile, skills_data)
        applied["skills"] = len(created_skills)

    # Experiences — replace all source="resume"
    experiences_data = edited_data.get("experiences", [])
    if experiences_data:
        profile.experiences.filter(source="resume").delete()
        for i, exp_data in enumerate(experiences_data):
            _create_experience(profile, exp_data, sort_order=i)
        applied["experiences"] = len(experiences_data)

    # Education — replace all source="resume"
    education_data = edited_data.get("education", [])
    if education_data:
        profile.education.filter(source="resume").delete()
        for i, edu_data in enumerate(education_data):
            _create_education(profile, edu_data, sort_order=i)
        applied["education"] = len(education_data)

    # Projects — replace all source="resume"
    projects_data = edited_data.get("projects", [])
    if projects_data:
        profile.projects.filter(source="resume").delete()
        for i, proj_data in enumerate(projects_data):
            _create_project(profile, proj_data, sort_order=i)
        applied["projects"] = len(projects_data)

    logger.info(
        "Confirmed parse run %s for user %s: %s",
        parse_run.id,
        user.id,
        applied,
    )

    return applied


def _create_profile_skills(
    profile: CandidateProfile, skills_data: list[dict]
) -> list[ProfileSkill]:
    """Create ProfileSkill records from parsed skills."""
    normalized_skills: dict[str, str] = {}
    for skill_data in skills_data:
        skill_name = skill_data.get("name", "").strip()
        if not skill_name:
            continue
        slug = skill_name.lower().replace(" ", "-").replace("/", "-")
        normalized_skills.setdefault(slug, skill_name)

    if not normalized_skills:
        return []

    existing_skills = Skill.objects.filter(slug__in=normalized_skills.keys())
    existing_by_slug = {skill.slug: skill for skill in existing_skills}

    missing_skill_objects = [
        Skill(slug=slug, display_name=display_name, category="")
        for slug, display_name in normalized_skills.items()
        if slug not in existing_by_slug
    ]
    if missing_skill_objects:
        Skill.objects.bulk_create(missing_skill_objects, ignore_conflicts=True)

    skill_ids = Skill.objects.filter(
        slug__in=normalized_skills.keys()
    ).values_list("id", flat=True)
    profile_skills = [
        ProfileSkill(
            profile=profile,
            skill_id=skill_id,
            source="resume",
        )
        for skill_id in skill_ids
    ]

    return ProfileSkill.objects.bulk_create(profile_skills)


def _parse_date_string(date_str: str) -> date | None:
    """Parse a date string in YYYY-MM or YYYY format to a date object."""
    if not date_str:
        return None
    try:
        parts = date_str.split("-")
        year = int(parts[0])
        month = int(parts[1]) if len(parts) > 1 else 1
        return date(year, month, 1)
    except (ValueError, IndexError):
        return None


def _create_experience(
    profile: CandidateProfile, data: dict, sort_order: int = 0
) -> ProfileExperience:
    """Create a ProfileExperience from parsed data."""
    return ProfileExperience.objects.create(
        profile=profile,
        company_name=data.get("company_name", "")[:255],
        title=data.get("title", "")[:255],
        start_date=_parse_date_string(data.get("start_date", "")),
        end_date=_parse_date_string(data.get("end_date", "")),
        is_current=data.get("is_current", False),
        description=data.get("description", ""),
        source="resume",
        sort_order=sort_order,
    )


def _create_education(
    profile: CandidateProfile, data: dict, sort_order: int = 0
) -> ProfileEducation:
    """Create a ProfileEducation from parsed data."""
    return ProfileEducation.objects.create(
        profile=profile,
        institution_name=data.get("institution_name", "")[:255],
        degree_name=data.get("degree_name", "")[:255],
        field_of_study=data.get("field_of_study", "")[:255],
        start_date=_parse_date_string(data.get("start_date", "")),
        end_date=_parse_date_string(data.get("end_date", "")),
        source="resume",
        sort_order=sort_order,
    )


def _create_project(
    profile: CandidateProfile, data: dict, sort_order: int = 0
) -> ProfileProject:
    """Create a ProfileProject from parsed data."""
    return ProfileProject.objects.create(
        profile=profile,
        name=data.get("name", "")[:255],
        description=data.get("description", ""),
        repo_url=data.get("repo_url", "")[:200] if data.get("repo_url") else "",
        source="resume",
        sort_order=sort_order,
    )
