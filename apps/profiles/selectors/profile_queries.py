from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, PermissionDenied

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
    safe_limit = max(1, min(limit, 50))
    qs = Skill.objects.only("id", "slug", "display_name", "category")
    if query:
        qs = qs.filter(display_name__icontains=query)
    if category:
        qs = qs.filter(category=category)
    return qs[:safe_limit]


def get_user_experience_or_404(*, user, experience_id) -> ProfileExperience:
    try:
        experience = ProfileExperience.objects.select_related("profile__user").get(pk=experience_id)
    except ProfileExperience.DoesNotExist as err:
        raise NotFound("Experience not found.") from err
    if experience.profile.user != user:
        raise PermissionDenied("You do not own this resource.")
    return experience


def get_user_education_or_404(*, user, education_id) -> ProfileEducation:
    try:
        education = ProfileEducation.objects.select_related("profile__user").get(pk=education_id)
    except ProfileEducation.DoesNotExist as err:
        raise NotFound("Education not found.") from err
    if education.profile.user != user:
        raise PermissionDenied("You do not own this resource.")
    return education


def get_user_project_or_404(*, user, project_id) -> ProfileProject:
    try:
        project = ProfileProject.objects.select_related("profile__user").get(pk=project_id)
    except ProfileProject.DoesNotExist as err:
        raise NotFound("Project not found.") from err
    if project.profile.user != user:
        raise PermissionDenied("You do not own this resource.")
    return project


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
