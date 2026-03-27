from django.contrib import admin

from apps.matching.models import (
    JobAnalysis,
    JobAnalysisEvidence,
    JobAnalysisGap,
    JobAnalysisRun,
    JobAnalysisScoreComponent,
    JobAnalysisStrength,
)


class JobAnalysisRunInline(admin.TabularInline):
    model = JobAnalysisRun
    extra = 0
    readonly_fields = ("run_type", "status", "score", "started_at", "completed_at")


class ScoreComponentInline(admin.TabularInline):
    model = JobAnalysisScoreComponent
    extra = 0
    readonly_fields = ("component_name", "score", "weight")


@admin.register(JobAnalysis)
class JobAnalysisAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "job_posting", "overall_score", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("user__email",)
    ordering = ("-created_at",)
    inlines = [JobAnalysisRunInline, ScoreComponentInline]


@admin.register(JobAnalysisRun)
class JobAnalysisRunAdmin(admin.ModelAdmin):
    list_display = ("id", "job_analysis", "run_type", "status", "score", "started_at", "completed_at")
    list_filter = ("run_type", "status")
    ordering = ("-created_at",)


@admin.register(JobAnalysisScoreComponent)
class JobAnalysisScoreComponentAdmin(admin.ModelAdmin):
    list_display = ("id", "job_analysis", "component_name", "score", "weight")
    list_filter = ("component_name",)


@admin.register(JobAnalysisStrength)
class JobAnalysisStrengthAdmin(admin.ModelAdmin):
    list_display = ("id", "job_analysis", "title", "category", "sort_order")
    list_filter = ("category",)
    ordering = ("sort_order",)


@admin.register(JobAnalysisGap)
class JobAnalysisGapAdmin(admin.ModelAdmin):
    list_display = ("id", "job_analysis", "title", "severity", "category", "sort_order")
    list_filter = ("severity", "category")
    ordering = ("sort_order",)


@admin.register(JobAnalysisEvidence)
class JobAnalysisEvidenceAdmin(admin.ModelAdmin):
    list_display = ("id", "job_analysis", "evidence_type", "source_entity_type", "relevance_score", "is_inferred")
    list_filter = ("evidence_type", "is_inferred")
