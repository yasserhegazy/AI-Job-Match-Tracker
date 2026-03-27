from django.contrib import admin

from apps.jobs.models import JobKeyword, JobParseRun, JobPosting, JobRequirement, JobSkill


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ("title", "company_name", "user", "source_type", "parsing_status", "is_archived", "created_at")
    list_filter = ("source_type", "parsing_status", "is_archived", "work_model")
    search_fields = ("title", "company_name", "user__email")
    ordering = ("-created_at",)


@admin.register(JobParseRun)
class JobParseRunAdmin(admin.ModelAdmin):
    list_display = ("job_posting", "parser_name", "status", "started_at", "completed_at")
    list_filter = ("status", "parser_name")
    ordering = ("-created_at",)


@admin.register(JobRequirement)
class JobRequirementAdmin(admin.ModelAdmin):
    list_display = ("job_posting", "category", "sort_order", "requirement_text_short")
    list_filter = ("category",)

    @admin.display(description="Requirement")
    def requirement_text_short(self, obj):
        return obj.requirement_text[:80]


@admin.register(JobSkill)
class JobSkillAdmin(admin.ModelAdmin):
    list_display = ("job_posting", "skill", "is_required", "mention_count")
    list_filter = ("is_required",)


@admin.register(JobKeyword)
class JobKeywordAdmin(admin.ModelAdmin):
    list_display = ("job_posting", "keyword", "frequency")
    ordering = ("-frequency",)
