from django.urls import path

from apps.profiles.api.views import (
    EducationDetailView,
    EducationListView,
    ExperienceDetailView,
    ExperienceListView,
    ProfileMeView,
    ProfileSkillsView,
    ProjectDetailView,
    ProjectListView,
    SkillSearchView,
    TargetRoleDetailView,
    TargetRolesView,
)

urlpatterns = [
    path("profiles/me", ProfileMeView.as_view(), name="profile-me"),
    path("profiles/me/target-roles", TargetRolesView.as_view(), name="profile-target-roles"),
    path("profiles/me/target-roles/<uuid:pk>", TargetRoleDetailView.as_view(), name="profile-target-role-detail"),
    path("profiles/me/skills", ProfileSkillsView.as_view(), name="profile-skills"),
    path("profiles/me/experiences", ExperienceListView.as_view(), name="profile-experiences"),
    path("profiles/me/experiences/<uuid:pk>", ExperienceDetailView.as_view(), name="profile-experience-detail"),
    path("profiles/me/education", EducationListView.as_view(), name="profile-education"),
    path("profiles/me/education/<uuid:pk>", EducationDetailView.as_view(), name="profile-education-detail"),
    path("profiles/me/projects", ProjectListView.as_view(), name="profile-projects"),
    path("profiles/me/projects/<uuid:pk>", ProjectDetailView.as_view(), name="profile-project-detail"),
    path("skills", SkillSearchView.as_view(), name="skill-search"),
]
