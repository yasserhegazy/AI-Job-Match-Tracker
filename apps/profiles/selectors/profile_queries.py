from django.db.models import QuerySet

from apps.profiles.models import (
    CandidateProfile,
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    ProfileTargetRole,
    Skill,
)


def get_profile_by_user(user) -> CandidateProfile | None:
    try:
        return CandidateProfile.objects.get(user=user)
    except CandidateProfile.DoesNotExist:
        return None


def get_profile_with_sections(user) -> CandidateProfile | None:
    try:
        return (
            CandidateProfile.objects.select_related("user")
            .prefetch_related(
                "target_roles",
                "skills__skill",
                "experiences",
                "education",
                "projects",
            )
            .get(user=user)
        )
    except CandidateProfile.DoesNotExist:
        return None


def get_target_roles(profile: CandidateProfile) -> QuerySet[ProfileTargetRole]:
    return profile.target_roles.all()


def get_profile_skills(profile: CandidateProfile) -> QuerySet[ProfileSkill]:
    return profile.skills.select_related("skill").all()


def get_experiences(profile: CandidateProfile) -> QuerySet[ProfileExperience]:
    return profile.experiences.all()


def get_education(profile: CandidateProfile) -> QuerySet[ProfileEducation]:
    return profile.education.all()


def get_projects(profile: CandidateProfile) -> QuerySet[ProfileProject]:
    return profile.projects.all()


def search_skills(query: str = "", category: str = "", limit: int = 20) -> QuerySet[Skill]:
    qs = Skill.objects.all()
    if query:
        qs = qs.filter(display_name__icontains=query)
    if category:
        qs = qs.filter(category=category)
    return qs[:limit]


def get_profile_completion_status(profile: CandidateProfile) -> dict:
    """Return which profile sections have data, plus overall percentage."""
    from apps.resumes.models import BaseResume

    has_basics = bool(profile.headline or profile.summary)
    has_target_roles = bool(profile.target_roles.all())
    has_skills = bool(profile.skills.all())
    has_experience = bool(profile.experiences.all())
    has_education = bool(profile.education.all())
    has_projects = bool(profile.projects.all())
    has_resume = BaseResume.objects.filter(user=profile.user, archived_at__isnull=True).exists()

    scored = [has_basics, has_skills, has_experience, has_education, has_resume]
    percentage = int((sum(scored) / len(scored)) * 100)

    return {
        "hasBasics": has_basics,
        "hasTargetRoles": has_target_roles,
        "hasSkills": has_skills,
        "hasExperience": has_experience,
        "hasEducation": has_education,
        "hasProjects": has_projects,
        "hasResume": has_resume,
        "percentage": percentage,
    }


def is_profile_completed(profile: CandidateProfile) -> bool:
    """Profile is considered complete when all five scored sections are filled."""
    status = get_profile_completion_status(profile)
    return status["percentage"] == 100
