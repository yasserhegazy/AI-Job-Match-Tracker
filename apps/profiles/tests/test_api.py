import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.profiles.models import ProfileTargetRole, Skill

User = get_user_model()


def get_auth_client(user):
    client = APIClient()
    token = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client


@pytest.mark.django_db
class TestProfileMeAPI:
    def test_get_profile(self):
        user = User.objects.create_user(email="test@example.com", password="password123", full_name="John Doe")
        client = get_auth_client(user)
        response = client.get("/api/v1/profiles/me")
        assert response.status_code == 200
        assert response.data["fullName"] == "John Doe"
        assert "completionStatus" in response.data

    def test_get_profile_unauthenticated(self):
        client = APIClient()
        response = client.get("/api/v1/profiles/me")
        assert response.status_code == 401

    def test_patch_profile(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.patch(
            "/api/v1/profiles/me",
            {
                "headline": "Senior Backend Engineer",
                "locationText": "New York",
            },
            format="json",
        )
        assert response.status_code == 200
        assert response.data["headline"] == "Senior Backend Engineer"
        assert response.data["locationText"] == "New York"

    def test_patch_profile_invalid_url(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.patch(
            "/api/v1/profiles/me",
            {
                "linkedinUrl": "not-a-url",
            },
            format="json",
        )
        assert response.status_code == 400


@pytest.mark.django_db
class TestTargetRolesAPI:
    def test_put_target_roles(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.put(
            "/api/v1/profiles/me/target-roles",
            {
                "roles": [
                    {"roleName": "Backend Engineer", "priority": 1},
                    {"roleName": "DevOps Engineer", "priority": 2},
                ]
            },
            format="json",
        )
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_get_target_roles(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        ProfileTargetRole.objects.create(profile=user.profile, role_name="Backend Engineer")
        client = get_auth_client(user)
        response = client.get("/api/v1/profiles/me/target-roles")
        assert response.status_code == 200
        assert len(response.data) == 1


@pytest.mark.django_db
class TestProfileSkillsAPI:
    def test_put_skills(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.put(
            "/api/v1/profiles/me/skills",
            {
                "skills": [
                    {"skillName": "Python", "proficiencyLevel": "advanced"},
                    {"skillName": "Django", "proficiencyLevel": "intermediate"},
                ]
            },
            format="json",
        )
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_get_skills(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        skill = Skill.objects.create(slug="python", display_name="Python")
        user.profile.skills.create(skill=skill, source="manual")
        client = get_auth_client(user)
        response = client.get("/api/v1/profiles/me/skills")
        assert response.status_code == 200
        assert len(response.data) == 1


@pytest.mark.django_db
class TestSkillSearchAPI:
    def test_search_skills(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        Skill.objects.create(slug="python", display_name="Python", category="language")
        Skill.objects.create(slug="django", display_name="Django", category="framework")
        client = get_auth_client(user)
        response = client.get("/api/v1/skills?search=py")
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["slug"] == "python"

    def test_search_skills_by_category(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        Skill.objects.create(slug="python", display_name="Python", category="language")
        Skill.objects.create(slug="django", display_name="Django", category="framework")
        client = get_auth_client(user)
        response = client.get("/api/v1/skills?category=framework")
        assert response.status_code == 200
        assert len(response.data) == 1


@pytest.mark.django_db
class TestExperienceAPI:
    def test_create_experience(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/profiles/me/experiences",
            {
                "companyName": "Acme Corp",
                "title": "Backend Developer",
                "startDate": "2022-01-01",
                "isCurrent": True,
            },
            format="json",
        )
        assert response.status_code == 201
        assert response.data["companyName"] == "Acme Corp"

    def test_list_experiences(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        user.profile.experiences.create(company_name="Acme", title="Dev", source="manual")
        client = get_auth_client(user)
        response = client.get("/api/v1/profiles/me/experiences")
        assert response.status_code == 200
        assert len(response.data) == 1

    def test_update_experience(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        exp = user.profile.experiences.create(company_name="Acme", title="Dev", source="manual")
        client = get_auth_client(user)
        response = client.patch(f"/api/v1/profiles/me/experiences/{exp.id}", {"title": "Senior Dev"}, format="json")
        assert response.status_code == 200
        assert response.data["title"] == "Senior Dev"

    def test_delete_experience(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        exp = user.profile.experiences.create(company_name="Acme", title="Dev", source="manual")
        client = get_auth_client(user)
        response = client.delete(f"/api/v1/profiles/me/experiences/{exp.id}")
        assert response.status_code == 204

    def test_cannot_access_other_user_experience(self):
        user1 = User.objects.create_user(email="user1@example.com", password="password123")
        user2 = User.objects.create_user(email="user2@example.com", password="password123")
        exp = user1.profile.experiences.create(company_name="Acme", title="Dev", source="manual")
        client = get_auth_client(user2)
        response = client.patch(f"/api/v1/profiles/me/experiences/{exp.id}", {"title": "Hacked"}, format="json")
        assert response.status_code == 403


@pytest.mark.django_db
class TestEducationAPI:
    def test_create_education(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/profiles/me/education",
            {
                "institutionName": "MIT",
                "degreeName": "BSc Computer Science",
            },
            format="json",
        )
        assert response.status_code == 201
        assert response.data["institutionName"] == "MIT"

    def test_delete_education(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        edu = user.profile.education.create(institution_name="MIT", source="manual")
        client = get_auth_client(user)
        response = client.delete(f"/api/v1/profiles/me/education/{edu.id}")
        assert response.status_code == 204


@pytest.mark.django_db
class TestProjectAPI:
    def test_create_project(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        client = get_auth_client(user)
        response = client.post(
            "/api/v1/profiles/me/projects",
            {
                "name": "AI Tracker",
                "description": "Job tracking app",
            },
            format="json",
        )
        assert response.status_code == 201
        assert response.data["name"] == "AI Tracker"

    def test_delete_project(self):
        user = User.objects.create_user(email="test@example.com", password="password123")
        proj = user.profile.projects.create(name="App", source="manual")
        client = get_auth_client(user)
        response = client.delete(f"/api/v1/profiles/me/projects/{proj.id}")
        assert response.status_code == 204
