from django.contrib import admin

from apps.applications.models import Application, ApplicationEvent, ApplicationNote, ApplicationStatusHistory


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("user", "job_posting", "status", "is_archived", "notes_count", "applied_at", "created_at")
    list_filter = ("status", "is_archived")
    search_fields = ("user__email",)
    ordering = ("-created_at",)


@admin.register(ApplicationStatusHistory)
class ApplicationStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("application", "from_status", "to_status", "changed_by", "created_at")
    ordering = ("-created_at",)


@admin.register(ApplicationNote)
class ApplicationNoteAdmin(admin.ModelAdmin):
    list_display = ("application", "note_type", "is_pinned", "created_at")
    list_filter = ("note_type", "is_pinned")
    ordering = ("-created_at",)


@admin.register(ApplicationEvent)
class ApplicationEventAdmin(admin.ModelAdmin):
    list_display = ("application", "event_type", "description", "occurred_at")
    list_filter = ("event_type",)
    ordering = ("-occurred_at",)
