import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

from apps.profiles.models import (
    CandidateProfile,
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    ProfileTargetRole,
    Skill,
)

User = get_user_model()


@pytest.mark.django_db
class TestCandidateProfile:
    def test_auto_created_on_user_registration(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        assert CandidateProfile.objects.filter(user=user).exists()

    def test_one_to_one_constraint(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        # Signal already created one
        with pytest.raises(IntegrityError):
            CandidateProfile.objects.create(user=user, full_name="Duplicate")

    def test_cascade_on_user_delete(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        profile_id = user.profile.id
        user.delete()
        assert not CandidateProfile.objects.filter(id=profile_id).exists()

    def test_str_representation(self):
        user = User.objects.create_user(email="test@example.com", password="password123", full_name="John")
        assert "John" in str(user.profile)


@pytest.mark.django_db
class TestProfileTargetRole:
    def test_create_target_role(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        role = ProfileTargetRole.objects.create(profile=user.profile, role_name="Backend Engineer")
        assert role.role_name == "Backend Engineer"
        assert role.priority == 1

    def test_cascade_on_profile_delete(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        ProfileTargetRole.objects.create(profile=user.profile, role_name="Backend Engineer")
        user.profile.delete()
        assert ProfileTargetRole.objects.count() == 0


@pytest.mark.django_db
class TestSkill:
    def test_slug_uniqueness(self):
        Skill.objects.create(slug="python", display_name="Python")
        with pytest.raises(IntegrityError):
            Skill.objects.create(slug="python", display_name="Python Duplicate")

    def test_display_name_uniqueness(self):
        Skill.objects.create(slug="python", display_name="Python")
        with pytest.raises(IntegrityError):
            Skill.objects.create(slug="python-lang", display_name="Python")


@pytest.mark.django_db
class TestProfileSkill:
    def test_unique_together(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        skill = Skill.objects.create(slug="python", display_name="Python")
        ProfileSkill.objects.create(profile=user.profile, skill=skill, source="manual")
        with pytest.raises(IntegrityError):
            ProfileSkill.objects.create(profile=user.profile, skill=skill, source="manual")

    def test_different_source_allowed(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        skill = Skill.objects.create(slug="python", display_name="Python")
        ProfileSkill.objects.create(profile=user.profile, skill=skill, source="manual")
        ps2 = ProfileSkill.objects.create(profile=user.profile, skill=skill, source="resume")
        assert ps2.source == "resume"


@pytest.mark.django_db
class TestProfileExperience:
    def test_ordering(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        from datetime import date

        ProfileExperience.objects.create(
            profile=user.profile,
            company_name="Old Co",
            title="Dev",
            start_date=date(2020, 1, 1),
            is_current=False,
            source="manual",
        )
        exp2 = ProfileExperience.objects.create(
            profile=user.profile,
            company_name="New Co",
            title="Sr Dev",
            start_date=date(2023, 1, 1),
            is_current=True,
            source="manual",
        )
        exps = list(user.profile.experiences.all())
        assert exps[0] == exp2  # current first


@pytest.mark.django_db
class TestProfileEducation:
    def test_create(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        edu = ProfileEducation.objects.create(
            profile=user.profile, institution_name="MIT", degree_name="BSc", source="manual"
        )
        assert edu.institution_name == "MIT"


@pytest.mark.django_db
class TestProfileProject:
    def test_create(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        proj = ProfileProject.objects.create(profile=user.profile, name="My App", source="manual")
        assert proj.name == "My App"
