from django.contrib import admin

from apps.resumes.models import BaseResume


@admin.register(BaseResume)
class BaseResumeAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "file_name", "file_type", "is_default", "parsing_status", "uploaded_at")
    list_filter = ("is_default", "parsing_status", "file_type")
    search_fields = ("title", "file_name", "user__email")
    ordering = ("-uploaded_at",)
