from django.contrib import admin

from apps.generation.models import (
    CoverLetter,
    GeneratedArtifactRun,
    ResumeVersion,
    ResumeVersionChange,
    ResumeVersionSection,
)


@admin.register(ResumeVersion)
class ResumeVersionAdmin(admin.ModelAdmin):
    list_display = (
        "version_label",
        "user",
        "base_resume",
        "job_posting",
        "status",
        "ats_score",
        "created_at",
    )
    list_filter = ("status",)
    search_fields = ("version_label", "user__email")
    readonly_fields = ("content", "token_usage", "ats_recommendations")


@admin.register(ResumeVersionSection)
class ResumeVersionSectionAdmin(admin.ModelAdmin):
    list_display = (
        "resume_version",
        "section_type",
        "is_modified",
        "user_edited",
        "sort_order",
    )
    list_filter = ("section_type", "is_modified", "user_edited")


@admin.register(ResumeVersionChange)
class ResumeVersionChangeAdmin(admin.ModelAdmin):
    list_display = (
        "resume_version_section",
        "change_type",
        "field_path",
        "created_at",
    )
    list_filter = ("change_type",)


@admin.register(CoverLetter)
class CoverLetterAdmin(admin.ModelAdmin):
    list_display = (
        "job_posting",
        "user",
        "tone",
        "status",
        "created_at",
    )
    list_filter = ("tone", "status")
    search_fields = ("user__email",)


@admin.register(GeneratedArtifactRun)
class GeneratedArtifactRunAdmin(admin.ModelAdmin):
    list_display = (
        "artifact_type",
        "artifact_id",
        "status",
        "model_name",
        "total_tokens",
        "cost_estimate",
        "started_at",
        "completed_at",
    )
    list_filter = ("artifact_type", "status")
