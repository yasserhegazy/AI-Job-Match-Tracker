from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.profiles.models import (
    CandidateProfile,
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    Skill,
)

MAX_PROFILE_SKILLS = 50


@transaction.atomic
def set_profile_skills(
    profile: CandidateProfile, skills_data: list[dict]
) -> list[ProfileSkill]:
    """Replace all manual profile skills atomically."""
    if len(skills_data) > MAX_PROFILE_SKILLS:
        raise ValidationError(
            {"skills": f"Maximum {MAX_PROFILE_SKILLS} skills allowed."}
        )

    profile.skills.filter(source="manual").delete()

    profile_skills = []
    for skill_data in skills_data:
        skill = _resolve_skill(skill_data)
        profile_skills.append(
            ProfileSkill(
                profile=profile,
                skill=skill,
                proficiency_level=skill_data.get("proficiency_level", ""),
                years_used=skill_data.get("years_used"),
                source="manual",
                is_primary=skill_data.get("is_primary", False),
            )
        )

    return ProfileSkill.objects.bulk_create(profile_skills)


def _resolve_skill(skill_data: dict) -> Skill:
    """Get or create a skill from skill_id or skill_name."""
    skill_id = skill_data.get("skill_id")
    skill_name = skill_data.get("skill_name", "").strip()

    if skill_id:
        try:
            return Skill.objects.get(id=skill_id)
        except Skill.DoesNotExist:
            raise ValidationError({"skills": f"Skill with id '{skill_id}' not found."})

    if skill_name:
        slug = skill_name.lower().replace(" ", "-").replace("/", "-")
        skill, _ = Skill.objects.get_or_create(
            slug=slug,
            defaults={"display_name": skill_name, "category": ""},
        )
        return skill

    raise ValidationError({"skills": "Each skill must have either skillId or skillName."})


def create_experience(
    profile: CandidateProfile, data: dict
) -> ProfileExperience:
    return ProfileExperience.objects.create(profile=profile, source="manual", **data)


def update_experience(experience: ProfileExperience, data: dict) -> ProfileExperience:
    for field, value in data.items():
        setattr(experience, field, value)
    experience.save()
    return experience


def delete_experience(experience: ProfileExperience) -> None:
    experience.delete()


def create_education(
    profile: CandidateProfile, data: dict
) -> ProfileEducation:
    return ProfileEducation.objects.create(profile=profile, source="manual", **data)


def update_education(education: ProfileEducation, data: dict) -> ProfileEducation:
    for field, value in data.items():
        setattr(education, field, value)
    education.save()
    return education


def delete_education(education: ProfileEducation) -> None:
    education.delete()


def create_project(
    profile: CandidateProfile, data: dict
) -> ProfileProject:
    return ProfileProject.objects.create(profile=profile, source="manual", **data)


def update_project(project: ProfileProject, data: dict) -> ProfileProject:
    for field, value in data.items():
        setattr(project, field, value)
    project.save()
    return project


def delete_project(project: ProfileProject) -> None:
    project.delete()
