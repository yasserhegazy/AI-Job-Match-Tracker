from datetime import date

import pytest
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError

from apps.profiles.models import (
    CandidateProfile,
    ProfileSkill,
    ProfileTargetRole,
    Skill,
)
from apps.profiles.services.create_profile import create_profile, update_profile
from apps.profiles.services.manage_profile_sections import (
    create_education,
    create_experience,
    create_project,
    delete_experience,
    set_profile_skills,
    update_experience,
)
from apps.profiles.services.manage_target_roles import set_target_roles

User = get_user_model()


@pytest.mark.django_db
class TestCreateProfile:
    def test_create_profile(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        # Signal already created one, so this should return existing
        profile = create_profile(user)
        assert profile.user == user
        assert CandidateProfile.objects.filter(user=user).count() == 1

    def test_idempotent(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        p1 = create_profile(user)
        p2 = create_profile(user)
        assert p1.id == p2.id


@pytest.mark.django_db
class TestUpdateProfile:
    def test_update_valid_fields(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        profile = update_profile(
            user.profile,
            {
                "headline": "Senior Developer",
                "summary": "Experienced engineer",
                "location_text": "San Francisco",
            },
        )
        assert profile.headline == "Senior Developer"
        assert profile.summary == "Experienced engineer"

    def test_ignores_invalid_fields(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        profile = update_profile(user.profile, {"invalid_field": "value"})
        assert not hasattr(profile, "invalid_field")


@pytest.mark.django_db
class TestSetTargetRoles:
    def test_create_roles(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        roles = set_target_roles(
            user.profile,
            [
                {"role_name": "Backend Engineer", "priority": 1},
                {"role_name": "Full-Stack Engineer", "priority": 2},
            ],
        )
        assert len(roles) == 2
        assert ProfileTargetRole.objects.filter(profile=user.profile).count() == 2

    def test_replace_roles(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        set_target_roles(user.profile, [{"role_name": "Backend Engineer"}])
        set_target_roles(user.profile, [{"role_name": "DevOps Engineer"}])
        roles = ProfileTargetRole.objects.filter(profile=user.profile)
        assert roles.count() == 1
        assert roles.first().role_name == "DevOps Engineer"

    def test_clear_roles(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        set_target_roles(user.profile, [{"role_name": "Backend Engineer"}])
        set_target_roles(user.profile, [])
        assert ProfileTargetRole.objects.filter(profile=user.profile).count() == 0

    def test_max_roles_exceeded(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        roles = [{"role_name": f"Role {i}"} for i in range(6)]
        with pytest.raises(ValidationError):
            set_target_roles(user.profile, roles)


@pytest.mark.django_db
class TestSetProfileSkills:
    def test_set_skills_by_name(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        skills = set_profile_skills(
            user.profile,
            [
                {"skill_name": "Python", "proficiency_level": "advanced"},
                {"skill_name": "Django", "proficiency_level": "intermediate"},
            ],
        )
        assert len(skills) == 2
        assert Skill.objects.filter(slug="python").exists()

    def test_set_skills_by_id(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        skill = Skill.objects.create(slug="python", display_name="Python")
        skills = set_profile_skills(
            user.profile,
            [
                {"skill_id": str(skill.id), "proficiency_level": "expert"},
            ],
        )
        assert len(skills) == 1
        assert skills[0].skill == skill

    def test_replaces_manual_skills(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        set_profile_skills(user.profile, [{"skill_name": "Python"}])
        set_profile_skills(user.profile, [{"skill_name": "Django"}])
        assert ProfileSkill.objects.filter(profile=user.profile, source="manual").count() == 1

    def test_missing_skill_identifier(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        with pytest.raises(ValidationError):
            set_profile_skills(user.profile, [{"proficiency_level": "beginner"}])


@pytest.mark.django_db
class TestExperienceCRUD:
    def test_create_experience(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        exp = create_experience(
            user.profile,
            {
                "company_name": "Acme Corp",
                "title": "Backend Developer",
                "start_date": date(2022, 1, 1),
                "is_current": True,
            },
        )
        assert exp.company_name == "Acme Corp"
        assert exp.source == "manual"

    def test_update_experience(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        exp = create_experience(user.profile, {"company_name": "Acme", "title": "Dev"})
        updated = update_experience(exp, {"title": "Senior Dev"})
        assert updated.title == "Senior Dev"

    def test_delete_experience(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        exp = create_experience(user.profile, {"company_name": "Acme", "title": "Dev"})
        delete_experience(exp)
        assert user.profile.experiences.count() == 0


@pytest.mark.django_db
class TestEducationCRUD:
    def test_create_education(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        edu = create_education(
            user.profile,
            {
                "institution_name": "MIT",
                "degree_name": "BSc Computer Science",
            },
        )
        assert edu.institution_name == "MIT"


@pytest.mark.django_db
class TestProjectCRUD:
    def test_create_project(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        proj = create_project(
            user.profile,
            {
                "name": "AI Tracker",
                "description": "Job tracking app",
            },
        )
        assert proj.name == "AI Tracker"
