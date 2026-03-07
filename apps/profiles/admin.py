from django.contrib import admin

from apps.profiles.models import (
    CandidateProfile,
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    ProfileTargetRole,
    Skill,
)


class TargetRoleInline(admin.TabularInline):
    model = ProfileTargetRole
    extra = 0


class ProfileSkillInline(admin.TabularInline):
    model = ProfileSkill
    extra = 0
    autocomplete_fields = ["skill"]


@admin.register(CandidateProfile)
class CandidateProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "headline", "location_text", "created_at")
    list_filter = ("work_mode_preference",)
    search_fields = ("full_name", "user__email", "headline")
    ordering = ("-created_at",)
    inlines = [TargetRoleInline, ProfileSkillInline]


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("display_name", "slug", "category")
    list_filter = ("category",)
    search_fields = ("display_name", "slug")
    ordering = ("display_name",)


@admin.register(ProfileExperience)
class ProfileExperienceAdmin(admin.ModelAdmin):
    list_display = ("title", "company_name", "profile", "start_date", "is_current")
    list_filter = ("is_current", "employment_type")
    search_fields = ("title", "company_name")
    ordering = ("-start_date",)


@admin.register(ProfileEducation)
class ProfileEducationAdmin(admin.ModelAdmin):
    list_display = ("institution_name", "degree_name", "profile", "end_date")
    search_fields = ("institution_name", "degree_name")
    ordering = ("-end_date",)


@admin.register(ProfileProject)
class ProfileProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "profile", "start_date")
    search_fields = ("name",)
    ordering = ("-start_date",)
