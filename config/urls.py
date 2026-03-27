from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.profiles.urls")),
    path("api/v1/", include("apps.resumes.urls")),
    path("api/v1/", include("apps.integrations.urls")),
    path("api/v1/", include("apps.jobs.urls")),
    path("api/v1/", include("apps.matching.urls")),
    path("api/v1/", include("apps.generation.urls")),
    path("api/v1/", include("apps.applications.urls")),
    path("api/v1/", include("apps.analytics.urls")),
]

if settings.DEBUG:
    from django.conf.urls.static import static

    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
